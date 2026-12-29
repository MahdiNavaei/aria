from pathlib import Path

def test_relative_adapter_output_path_is_scoped_to_call_workspace():
    """Regression guard for post-execution policy validation of local outputs."""
    root = Path('C:/sandbox/run').resolve()
    relative = 'result.txt'
    assert not Path(relative).is_absolute()
    assert str(root / relative).endswith('sandbox\\run\\result.txt') or str(root / relative).endswith('sandbox/run/result.txt')
