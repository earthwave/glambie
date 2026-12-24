import sys
from unittest.mock import patch

from glambie.entrypoint import main


@patch.object(
    sys, "argv", ["glambie", "tests/test_data/configs/test_config_empty.yaml", "-q"]
)
def test_main(capsys):
    with patch("glambie.entrypoint.run_glambie_assessment") as run_assessment:
        main()
    run_assessment.assert_called_once()
    assert run_assessment.call_args.kwargs["glambie_run_config"].area_change_type == "static"
    assert run_assessment.call_args.kwargs["output_path_handler"] is None
    stdout = str(capsys.readouterr())
    assert "GlaMBIE" in stdout
