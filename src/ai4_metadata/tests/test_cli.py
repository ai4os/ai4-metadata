"""Unit tests for the command line interface."""

import itertools

import pytest
import rdflib
import typer.testing

import ai4_metadata
from ai4_metadata import cli
from ai4_metadata import utils

runner = typer.testing.CliRunner()
app = cli.app


# Test validation


def test_cli_validate(valid_instance_files):
    """Test the CLI with a valid instance."""
    for aux in valid_instance_files:
        result = runner.invoke(app, ["validate", aux.as_posix()])
        assert result.exit_code == 0
        assert "Success" in result.stdout


def test_cli_validate_quiet(valid_instance_files):
    """Test the CLI with a valid instance and the quiet flag."""
    for aux in valid_instance_files:
        result = runner.invoke(app, ["validate", aux.as_posix(), "--quiet"])
        assert result.exit_code == 0
        assert not result.stdout


def test_cli_validate_list_deprecated(valid_instance_files):
    """Test the CLI with a list of valid instances."""
    result = runner.invoke(
        app, ["validate"] + [aux.as_posix() for aux in valid_instance_files]
    )
    assert result.exit_code == 0
    assert "Success" in result.stdout
    assert "Warning" in result.stderr


def test_cli_metadata_file_not_found(not_found_instance_files):
    """Test the CLI with a metadata file that does not exist."""
    for aux in not_found_instance_files:
        result = runner.invoke(app, ["validate", aux.as_posix()])
        assert result.exit_code == 2
        assert "Error" in result.stderr


def test_cli_metadata_file_not_found_quiet(not_found_instance_files):
    """Test the CLI with a metadata file that does not exist and the quiet flag."""
    for aux in not_found_instance_files:
        result = runner.invoke(app, ["validate", aux.as_posix(), "--quiet"])
        assert result.exit_code == 2
        assert "Error" in result.stderr


def test_cli_invalid_instance(invalid_instance_files):
    """Test the CLI with an invalid instance."""
    for aux in invalid_instance_files:
        result = runner.invoke(app, ["validate", aux.as_posix()])
        assert result.exit_code == 1
        assert "Error" in result.stderr


def test_cli_invalid_schema(invalid_schema_file, valid_instance_files):
    """Test the CLI with an invalid schema."""
    for aux in valid_instance_files:
        result = runner.invoke(
            app, ["validate", aux.as_posix(), "--schema", invalid_schema_file]
        )
        assert result.exit_code == 3
        assert "Error" in result.stderr


def test_cli_unexpected_error(valid_instance_files):
    """Test the CLI with an unexpected error."""
    for aux in valid_instance_files:
        result = runner.invoke(app, ["validate", aux.as_posix(), "--schema", "."])
        assert result.exit_code == 4
        assert "Error" in result.stderr


# Test version is eager


def test_version():
    """Test the version option is eager."""
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert ai4_metadata.__version__ in result.stdout


# Test mapping generation

# MLDCAT-AP


@pytest.mark.usefixtures("local_mldcat_context")
def test_mldcat_app_generate_mapping(valid_instance_files):
    """Test the CLI with a valid instance."""
    formats = ["jsonld", "ttl", "xml"]
    for aux_file, output in itertools.product(valid_instance_files, formats):
        result = runner.invoke(
            app,
            [
                "map",
                "mldcat-ap",
                aux_file.as_posix(),
                "--output-format",
                output,
            ],
        )
        assert result.exit_code == 0
        if output == "xml":
            assert len(rdflib.Graph().parse(data=result.stdout, format="xml")) > 0


@pytest.mark.usefixtures("local_mldcat_context")
def test_mldcat_app_xml_file(valid_instance_files, tmp_path):
    """The CLI writes a valid UTF-8 RDF/XML file."""
    output = tmp_path / "metadata.xml"
    result = runner.invoke(
        app,
        [
            "map",
            "mldcat-ap",
            valid_instance_files[0].as_posix(),
            "--output-format",
            "xml",
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    assert not result.stdout
    assert len(rdflib.Graph().parse(data=output.read_text("utf-8"), format="xml")) > 0


def test_mldcat_app_invalid_output_format(valid_instance_files):
    """The CLI rejects unsupported output formats."""
    result = runner.invoke(
        app,
        [
            "map",
            "mldcat-ap",
            valid_instance_files[0].as_posix(),
            "--output-format",
            "invalid_format",
        ],
    )
    assert result.exit_code == 2


def test_mldcat_app_invalid_metadata(invalid_instance_files):
    """Test the CLI with an invalid instance."""
    for aux in invalid_instance_files:
        result = runner.invoke(
            app,
            [
                "map",
                "mldcat-ap",
                aux.as_posix(),
                "--output-format",
                "jsonld",
            ],
        )
        assert result.exit_code == 1


# FAIR4ML


def test_fair4ml_generate_mapping(valid_instance_files):
    """Test the CLI with a valid instance."""
    formats = ["jsonld", "ttl"]
    for aux_file, output in itertools.product(valid_instance_files, formats):
        result = runner.invoke(
            app,
            [
                "map",
                "fair4ml",
                aux_file.as_posix(),
                "--output-format",
                output,
            ],
        )
        assert result.exit_code == 0


def test_fair4ml_invalid_metadata(invalid_instance_files):
    """Test the CLI with an invalid instance."""
    for aux in invalid_instance_files:
        result = runner.invoke(
            app,
            [
                "map",
                "fair4ml",
                aux.as_posix(),
                "--output-format",
                "jsonld",
            ],
        )
        assert result.exit_code == 1


# Map back to AI4 metadata


def test_map_ai4_round_trip(valid_instance_files, tmp_path):
    """Test mapping an MLDCAT-AP document back into AI4 metadata."""
    for aux_file in valid_instance_files:
        mldcat = tmp_path / "out.mldcat.jsonld"
        result = runner.invoke(
            app,
            [
                "map",
                "mldcat-ap",
                aux_file.as_posix(),
                "--output-format",
                "jsonld",
                "-o",
                mldcat.as_posix(),
            ],
        )
        assert result.exit_code == 0, result.stdout

        back = tmp_path / "out.ai4.json"
        result = runner.invoke(
            app,
            [
                "map",
                "ai4",
                mldcat.as_posix(),
                "--input-profile",
                "mldcat-ap",
                "-o",
                back.as_posix(),
            ],
        )
        assert result.exit_code == 0, result.stdout
        original = utils.load_json(aux_file)
        assert utils.load_json(back) == original


def test_map_ai4_rejects_non_mldcat(valid_instance_files):
    """Test that an input that is not MLDCAT-AP is rejected."""
    for aux in valid_instance_files:
        result = runner.invoke(
            app,
            [
                "map",
                "ai4",
                aux.as_posix(),
                "--input-profile",
                "mldcat-ap",
            ],
        )
        assert result.exit_code == 1
        assert "Error" in result.stderr
