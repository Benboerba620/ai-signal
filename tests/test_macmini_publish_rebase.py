"""Publish checkpoint against a remote that moved (box and mini both push main)."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import macmini_feed as local

# Keep the developer's global/system identity out of the simulation.
ISOLATED = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}
for name in ('GIT_AUTHOR_NAME', 'GIT_AUTHOR_EMAIL', 'GIT_COMMITTER_NAME', 'GIT_COMMITTER_EMAIL', 'EMAIL'):
    ISOLATED[name] = ''


class PublishRebaseTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ISOLATED)
        env.start()
        for name in ('GIT_AUTHOR_NAME', 'GIT_AUTHOR_EMAIL', 'GIT_COMMITTER_NAME', 'GIT_COMMITTER_EMAIL', 'EMAIL'):
            os.environ.pop(name, None)
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.remote = self.d/'remote.git'
        seed = self.d/'seed'
        seed.mkdir()
        local.command(['git', 'init', '--bare', '-b', 'main', str(self.remote)], self.d)
        self.git(seed, 'init', '-b', 'main')
        (seed/'scripts').mkdir()
        (seed/'scripts/validate_feeds.py').write_text('raise SystemExit(0)\n')
        (seed/'feeds/transcripts').mkdir(parents=True)
        (seed/'feeds/podcast-inbox').mkdir()
        (seed/'feeds/podcast-inbox/.keep').write_text('')
        (seed/'.github/workflows').mkdir(parents=True)
        (seed/'.github/workflows/daily-digest.yml').write_text('on:\n  workflow_dispatch:\n')
        for path in local.PATHS[:-1]:
            (seed/path).write_text('{}\n')
        self.git(seed, 'add', '.')
        self.git(seed, 'commit', '-m', 'Initial')
        self.git(seed, 'push', str(self.remote), 'main')
        # Box checkout: like /workspace/ai-signal-prod before the fallback,
        # no identity at all, and Git may not guess one.
        self.box = self.clone('box')
        self.git(self.box, 'config', 'user.useConfigOnly', 'true')
        self.mini = self.clone('mini')
        self.git(self.mini, 'config', 'user.name', 'yibo-mini')
        self.git(self.mini, 'config', 'user.email', 'mini@example.invalid')
        self.run_dir = self.d/'state/run'
        self.run_dir.mkdir(parents=True)
        self.journal = self.d/'state/publication.json'
        for name, value in (('JOURNAL', self.journal), ('EVIDENCE', self.run_dir/'diagnostic.log'),
                            ('ACTIONS', []), ('REPAIR_DIR', None), ('RETENTION_DIR', None), ('DEADLINE', None)):
            p = patch.object(local, name, value)
            p.start()
            self.addCleanup(p.stop)

    def git(self, root, *args):
        return local.command(['git', *args], root)

    def raw_git(self, root, *args):
        # Without the runner's identity injection, as a human/mini would.
        from feed_resilience import process
        return process(['git', *args], cwd=root, timeout=60)

    def clone(self, name):
        local.command(['git', 'clone', str(self.remote), name], self.d)
        return self.d/name

    def mini_pushes(self, path, text):
        (self.mini/path).parent.mkdir(parents=True, exist_ok=True)
        (self.mini/path).write_text(text)
        for args in (('add', path), ('commit', '-m', 'Publish verified local podcast transcripts'),
                     ('push', 'origin', 'main')):
            self.assertEqual(self.raw_git(self.mini, *args).returncode, 0)

    def test_checkpoint_rebases_over_concurrent_mini_commit_without_local_identity(self):
        self.mini_pushes('feeds/podcast-inbox/abc.json', '{"mini":true}\n')
        (self.box/'feeds/feed-podcasts.json').write_text('{"fresh":true}\n')
        head = local.checkpoint(self.box)
        self.assertEqual(head, self.git(self.box, 'rev-parse', 'origin/main'))
        self.assertEqual(self.git(self.box, 'show', 'HEAD:feeds/podcast-inbox/abc.json'), '{"mini":true}')
        self.assertEqual(self.git(self.box, 'show', 'HEAD:feeds/feed-podcasts.json'), '{"fresh":true}')
        self.assertEqual(self.git(self.box, 'log', '-1', '--format=%cn'), 'ai-signal-box')
        self.assertFalse(local.rebase_in_progress(self.box))
        self.assertFalse(self.journal.exists())

    def test_conflicting_rebase_is_aborted_and_journal_resumes_publication(self):
        self.mini_pushes('feeds/feed-podcasts.json', '{"mini":true}\n')
        (self.box/'feeds/feed-podcasts.json').write_text('{"box":true}\n')
        with self.assertRaises(local.OperationError) as caught:
            local.checkpoint(self.box)
        self.assertEqual(caught.exception.kind, 'publication_rebase_aborted')
        self.assertFalse(local.rebase_in_progress(self.box))
        self.assertEqual(self.git(self.box, 'branch', '--show-current'), 'main')
        self.assertEqual(self.git(self.box, 'status', '--porcelain'), '')
        head = self.git(self.box, 'rev-parse', 'HEAD')
        self.assertEqual(self.git(self.box, 'show', 'HEAD:feeds/feed-podcasts.json'), '{"box":true}')
        self.assertEqual(json.loads(self.journal.read_text())['commit'], head)
        record = json.loads((self.run_dir/'rebase-aborted.json').read_text())
        self.assertEqual(record['conflicted_paths'], ['feeds/feed-podcasts.json'])
        self.assertEqual(record['local_commit'], head)
        self.assertEqual(record['head_after_abort'], head)
        self.assertEqual(local.ACTIONS[-1]['kind'], 'rebase_aborted')
        # Once the remote side no longer conflicts, the saved journal lets the
        # next run publish the same local commit with no manual cleanup.
        self.mini_pushes('feeds/feed-podcasts.json', '{"box":true}\n')
        with patch.object(local, 'command', side_effect=self.no_gh(local.command)):
            local.recover_publication(self.box)
        self.assertEqual(self.git(self.box, 'rev-parse', 'HEAD'), self.git(self.box, 'rev-parse', 'origin/main'))
        self.assertFalse(self.journal.exists())

    @staticmethod
    def no_gh(real):
        def run(args, *rest, **kw):
            return '[]' if args[0] == 'gh' else real(args, *rest, **kw)
        return run

    def test_preflight_aborts_rebase_left_by_killed_run(self):
        self.mini_pushes('feeds/feed-podcasts.json', '{"mini":true}\n')
        (self.box/'feeds/feed-podcasts.json').write_text('{"box":true}\n')
        self.git(self.box, 'commit', '-am', 'Feed update (Mac mini) local')
        local_head = self.git(self.box, 'rev-parse', 'HEAD')
        self.assertNotEqual(self.raw_git(self.box, '-c', 'user.name=x', '-c', 'user.email=x@x',
                                         'pull', '--rebase', 'origin', 'main').returncode, 0)
        self.assertTrue(local.rebase_in_progress(self.box))
        with patch.object(local, 'JOURNAL', None), self.assertRaises(local.OperationError):
            local.preflight_publish(self.box)  # diverged history still stops before gh/pull ff
        self.assertFalse(local.rebase_in_progress(self.box))
        self.assertEqual(self.git(self.box, 'rev-parse', 'HEAD'), local_head)
        self.assertEqual(local.ACTIONS[0]['reason'], 'stale_rebase_from_previous_run')

    # 2026-12-09 regression: the first formal run after the retention fix was
    # pushed imported the old macmini_feed/macmini_recovery, pulled the fix in
    # preflight, then kept publishing with the old in-memory code (no prune).
    def preflight_without_gh(self):
        real = local.command
        def fake(args, cwd=local.ROOT, timeout=120):
            return '[]' if args[0] == 'gh' else real(args, cwd, timeout)
        with patch.object(local, 'command', fake), patch.object(local, 'JOURNAL', None):
            return local.preflight_publish(self.box)

    def test_preflight_reports_when_pull_changes_producer_scripts(self):
        self.mini_pushes('feeds/podcast-inbox/a.json', '{}\n')
        self.assertFalse(self.preflight_without_gh())  # data-only pull: keep running
        self.mini_pushes('scripts/macmini_recovery.py', '# retention prune fix\n')
        self.assertTrue(self.preflight_without_gh())
        self.assertTrue((self.box/'scripts/macmini_recovery.py').exists())
        self.assertFalse(self.preflight_without_gh())  # nothing new on the next call

    def run_args(self):
        import argparse
        missing = str(self.d/'missing')
        return argparse.Namespace(publish=True, scope='all', state_dir=str(self.d/'runs'),
                                  asr_python=missing, transcriber=missing, model_cache=missing,
                                  audio_proxy=None, notifier_module=None, auto_repair=False)

    def test_run_restarts_once_instead_of_publishing_with_stale_code(self):
        state = self.d/'runs'
        env = {k: v for k, v in os.environ.items() if k != local.RESTART_ENV}
        with patch.dict(os.environ, env, clear=True), patch.object(local, 'preflight_publish', return_value=True):
            self.assertEqual(local.run(self.run_args(), root=self.box), local.RESTART)
        # Not a failure: circuit counter, latest report and alerts are untouched.
        self.assertFalse((state/'health-all.json').exists())
        self.assertFalse((state/'latest.json').exists())
        self.assertFalse((state/'active.json').exists())
        reports = list(state.glob('*/report.json'))
        self.assertEqual(json.loads(reports[0].read_text())['status'], local.RESTART)
        # The restarted process (flag set) carries on instead of looping.
        with patch.dict(os.environ, {local.RESTART_ENV: '1'}), \
                patch.object(local, 'preflight_publish', return_value=True):
            self.assertEqual(local.run(self.run_args(), root=self.box), 1)
        self.assertEqual(json.loads((state/'latest.json').read_text())['failure_kind'], 'missing_local_runtime')

    def test_restart_replaces_process_with_guard_flag(self):
        with patch.object(local.os, 'execve') as execve:
            self.assertEqual(local.restart_if_updated(0), 0)
            execve.assert_not_called()
            local.restart_if_updated(local.RESTART)
        program, argv, env = execve.call_args[0]
        self.assertEqual(argv[1:], sys.argv)
        self.assertEqual(env[local.RESTART_ENV], '1')


if __name__ == '__main__':
    unittest.main()
