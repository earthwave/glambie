import sys
from unittest.mock import MagicMock, patch

import pytest

from glambie.entrypoint import main


@patch.object(sys, "argv", ["glambie", "tests/test_data/configs/test_config_empty.yaml", "-q"])
@patch("glambie.entrypoint.run_glambie_assessment")
def test_main(mock_run_assessment: MagicMock, capsys: pytest.CaptureFixture[str]):
    main()
    stdout = str(capsys.readouterr())
    assert "GlaMBIE" in stdout
    mock_run_assessment.assert_called_once()
    assert mock_run_assessment.call_args.kwargs["glambie_run_config"].area_change_type == "static"
    assert mock_run_assessment.call_args.kwargs["output_path_handler"] is None
