"""Non-destructive merge of photo reference caches across concurrent GitHub commits."""

def merge_reference_caches(upstream, local):
    if upstream.get('model') != local.get('model'):
        raise ValueError('Cannot merge reference embeddings from different models')
    merged = {'model': upstream['model'], 'items': dict(upstream.get('items', {}))}
    for url, candidate in local.get('items', {}).items():
        if not isinstance(candidate, dict):
            continue
        current = merged['items'].get(url)
        if (current is None
                or ('vector' in candidate and 'vector' not in current)
                or ('vector' not in candidate and 'vector' not in current
                    and candidate.get('attempt', 0) > current.get('attempt', 0))):
            merged['items'][url] = candidate
    return merged


def _test_merge():
    upstream = {'model': 'm', 'items': {
        'success': {'vector': [1], 'hash': 'a'},
        'remote-only': {'vector': [2], 'hash': 'b'},
        'retry': {'attempt': 10},
    }}
    local = {'model': 'm', 'items': {
        'success': {'attempt': 20},
        'local-only': {'vector': [3], 'hash': 'c'},
        'retry': {'vector': [4], 'hash': 'd'},
    }}
    merged = merge_reference_caches(upstream, local)
    assert len(merged['items']) == 4
    assert merged['items']['success']['vector'] == [1]
    assert merged['items']['retry']['vector'] == [4]
    assert merged['items']['remote-only']['vector'] == [2]
    assert merged['items']['local-only']['vector'] == [3]
    assert len(upstream['items']) == 3
    try:
        merge_reference_caches(upstream, {'model': 'other', 'items': {}})
        raise AssertionError('Different embedding models must not be merged')
    except ValueError:
        pass


def _test_rebase_roundtrip():
    """Exercise Git's real rebase conflict stages and resolution procedure."""
    import json
    import os
    import subprocess
    import tempfile
    from pathlib import Path

    def git(cwd, *args, check=True):
        return subprocess.run(['git', *args], cwd=cwd, check=check,
                              capture_output=True, text=True)

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        remote = root / 'origin.git'
        original = root / 'original'
        worker = root / 'worker'
        git(root, '-c', 'init.defaultBranch=main', 'init', '--bare', str(remote))
        git(root, 'clone', str(remote), str(original))
        git(original, 'config', 'user.name', 'Test')
        git(original, 'config', 'user.email', 'test@example.invalid')
        cachepath = original / 'photos' / 'reference-features.json'
        cachepath.parent.mkdir()
        cachepath.write_text(json.dumps({'model': 'm', 'items': {}}))
        git(original, 'add', '.')
        git(original, 'commit', '-m', 'Initial reference cache')
        git(original, 'push', '-u', 'origin', 'HEAD:main')
        git(root, '--git-dir', str(remote), 'symbolic-ref', 'HEAD', 'refs/heads/main')
        git(root, 'clone', str(remote), str(worker))
        git(worker, 'config', 'user.name', 'Test')
        git(worker, 'config', 'user.email', 'test@example.invalid')
        wc = worker / 'photos' / 'reference-features.json'
        wc.write_text(json.dumps({'model': 'm', 'items': {'worker': {'vector': [1]}}}))
        git(worker, 'add', '.')
        git(worker, 'commit', '-m', 'Worker features')
        cachepath.write_text(json.dumps({'model': 'm', 'items': {'other': {'vector': [2]}}}))
        git(original, 'add', '.')
        git(original, 'commit', '-m', 'Concurrent features')
        git(original, 'push')
        assert git(worker, 'pull', '--rebase', check=False).returncode != 0
        assert git(worker, 'diff', '--name-only', '--diff-filter=U').stdout.splitlines() == ['photos/reference-features.json']
        upstream = json.loads(git(worker, 'show', ':2:photos/reference-features.json').stdout)
        local = json.loads(git(worker, 'show', ':3:photos/reference-features.json').stdout)
        wc.write_text(json.dumps(merge_reference_caches(upstream, local)))
        git(worker, 'add', 'photos/reference-features.json')
        git(worker, '-c', 'core.editor=true', 'rebase', '--continue')
        git(worker, 'push')
        final = json.loads(cachepath.read_text())
        git(original, 'pull', '--ff-only')
        final = json.loads(cachepath.read_text())
        assert set(final['items']) == {'worker', 'other'}


def _test_pending_rotation():
    """Replay the actual retry loop without network, model or publishing."""
    from pathlib import Path
    from types import SimpleNamespace
    source = Path(__file__).with_name('expand_photos.py').read_text(encoding='utf-8')
    loop = source[source.index('retry_pool='):source.index('\nqueries=')]
    pending = {str(i): {'src': str(i), 'source': 'article'} for i in range(55)}
    pending['old']={'src':'old','source':'article','publishedAt':'old'}
    calls = []

    def assess(entry, *_):
        calls.append(entry['src'])
        return (None, None) if entry['src'] == '4' else ('hold', None)

    env = dict(start=0,end=1,in_window=lambda value,start,end:value!='old',known_pending=pending, bounded_assess=assess,
               time=SimpleNamespace(monotonic=lambda: 0), deadline=500,
               exclude=None, hashes=[], blocked=set(), out=[], checked={},
               atomic=lambda *_: None, publish=lambda: None, p=None,
               previous={}, checkpoint=None, progress={})
    for _ in range(2):
        env['seen'] = {'0'}
        exec(loop, env)
    assert calls == [str(i) for i in range(1, 49)]
    assert '4' not in pending and env['out'] == [{'src': '4', 'source': 'article'}]
    assert pending['1']['reason'] == 'hold' and 'reason' not in pending['49']
    env.update(seen=set(), deadline=60)
    before = list(pending)
    exec(loop, env)
    assert list(pending) == before and len(calls) == 48


def _test_background_policy():
    """Exercise production gates offline, without downloading either model."""
    import ast
    import re
    import urllib.parse
    import datetime
    from pathlib import Path
    tree = ast.parse(Path(__file__).with_name('photo_quality.py').read_text(encoding='utf-8'))
    funcs = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name in ('matches_preference', 'group_evidence','in_window','published_photo')]
    env = {'re': re, 'urllib': urllib,'datetime':datetime}
    exec(compile(ast.Module(body=funcs, type_ignores=[]), 'photo_quality.py', 'exec'), env)
    window=env['in_window']
    start=datetime.datetime.fromisoformat('2026-10-01T00:17:00+00:00')
    end=datetime.datetime.fromisoformat('2026-11-01T00:17:00+00:00')
    assert window('2026-11-01T09:17:00+09:00',start,end)
    assert window('2026-10-03',start,end)
    for value in (None,'bad','2026-10-01','2026-10-01T00:17:00Z','2026-11-01T00:17:01Z'):
        assert not window(value,start,end)
    class Article:
        def __init__(self, stamp):
            self.stamp = stamp

        def select(self, selector):
            if 'og:image' in selector:
                return [{'content': '/photos/a.jpg'}]
            if 'published_time' in selector:
                return [{'content': self.stamp}]
            return []

    import json
    env.update(json=json, article_page=lambda url: Article(url.split('/')[-1]))
    photo = {'src': 'https://example.org/photos/a.jpg', 'source': 'https://example.org/2026-10-03'}
    published = env['published_photo']
    assert published(photo, start, end) == '2026-10-03'
    assert not published(dict(photo, src='https://example.org/photos/b.jpg'), start, end)
    for date in ('unknown', '2026-09-30', '2026-11-02'):
        assert not published(dict(photo, source='https://example.org/'+date), start, end)
    matches, evidence = env['matches_preference'], env['group_evidence']
    assert matches([.94,.92,.90],[.80,.79,.78])
    assert not matches([.94,.92,.90],[.86,.72,.71])  # one close negative
    assert not matches([.89,.88,.79],[.60,.59,.58])  # third positive too weak
    assert not matches([.90,.90,.90],[.84,.84,.84])  # mean margin too small
    assert not matches([.94,.92],[])
    assert evidence({'src':'https://www.nogizaka46.com/files/image.jpg'})
    assert evidence({'title':'乃木坂４６ ライブ'})
    assert not evidence({'src':'https://nogizaka46.com.example.org/file'})
    for title in ('日向坂46', '乃木坂46の曲を歌うAKB48', '乃木坂46と櫻坂46', ''):
        assert not evidence({'title':title})


if __name__ == '__main__':
    _test_background_policy()
    _test_pending_rotation()
    _test_merge()
    _test_rebase_roundtrip()
    print('Photo checkpoint cache merge and Git rebase tests passed')
