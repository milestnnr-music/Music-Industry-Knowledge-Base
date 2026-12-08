from pathlib import Path

from vault.validate import validate_vault

ROOT = Path(__file__).resolve().parents[1]


def test_vault_validate_passes() -> None:
    result = validate_vault(ROOT)
    assert result.ok, [f"{i.relative}: {i.message}" for i in result.errors]
    assert len(result.ids) >= 30