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


if __name__ == '__main__':
    _test_merge()
    print('Photo checkpoint cache merge tests passed')
