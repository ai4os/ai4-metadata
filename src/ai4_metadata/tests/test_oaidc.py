"""Offline tests for OAI Dublin Core mapping and CLI output."""

import copy
import json
import pathlib
from xml.etree import ElementTree

import pytest
import yaml
from typer.testing import CliRunner

from ai4_metadata import cli, exceptions, generate, metadata
from ai4_metadata.mapping import registry
from ai4_metadata.mapping.profiles import base
from ai4_metadata.mapping.profiles import oaidc

runner = CliRunner()


@pytest.fixture
def dc_metadata():
    """Provide all mapped fields, including repeated values and additional links."""
    return {
        "metadata_version": "3.0.0",
        "title": '  Módulo <modelo> & "日本語"  ',
        "author": ["Author1", "José & María", "Author1"],
        "summary": "Summary",
        "description": "**Description**\nwith a new line",
        "tags": ["tag", "duplicate"],
        "tasks": ["duplicate", "task"],
        "categories": ["category"],
        "identifier": "urn:example:model",
        "links": {
            "self": "https://example.org/metadata",
            "zenodo_doi": "https://doi.org/10.5281/zenodo.123",
            "source_code": "https://example.org/code",
            "docker_image": "https://example.org/image",
            "documentation": "https://example.org/docs",
            "dataset": "https://example.org/data",
            "weights": "https://example.org/weights",
            "custom": "https://example.org/data",
        },
        "dates": {"created": "2026-01-01", "updated": "2026-02-01"},
        "resources": {"unmapped": True},
    }


def elements(xml):
    """Return the ordered local element names and text from XML."""
    return [
        (child.tag.removeprefix(f"{{{oaidc.DC}}}"), child.text)
        for child in ElementTree.fromstring(xml)
    ]


def test_complete_mapping(dc_metadata):
    """Preserve mapping order, namespaces, repeated values, and original input."""
    original = copy.deepcopy(dc_metadata)
    xml = oaidc.generate_mapping(dc_metadata)
    root = ElementTree.fromstring(xml)
    assert xml.startswith("<?xml")
    assert root.tag == f"{{{oaidc.OAI_DC}}}dc"
    assert root.attrib == {f"{{{oaidc.XSI}}}schemaLocation": oaidc.SCHEMA_LOCATION}
    for prefix, uri in (("oai_dc", oaidc.OAI_DC), ("dc", oaidc.DC), ("xsi", oaidc.XSI)):
        assert f'xmlns:{prefix}="{uri}"' in xml
    expected = [
        ("title", dc_metadata["title"]),
        *[("creator", author) for author in dc_metadata["author"]],
        ("description", dc_metadata["summary"]),
        ("description", dc_metadata["description"]),
        *[
            ("subject", v)
            for v in ["tag", "duplicate", "duplicate", "task", "category"]
        ],
        ("identifier", dc_metadata["identifier"]),
        ("identifier", dc_metadata["links"]["zenodo_doi"]),
        *[
            ("relation", v)
            for k, v in dc_metadata["links"].items()
            if k != "zenodo_doi"
        ],
        ("date", "2026-01-01"),
        ("type", "Software"),
    ]
    assert elements(xml) == expected
    assert all(child.tag.startswith(f"{{{oaidc.DC}}}") for child in root)
    assert "&lt;modelo&gt; &amp;" in xml
    assert dc_metadata == original


@pytest.mark.parametrize("description, count", [("same", 1), ("same ", 2)])
def test_description_deduplication(description, count):
    """Only exactly identical descriptions are deduplicated."""
    result = elements(
        oaidc.generate_mapping(
            {"title": "Example", "summary": "same", "description": description}
        )
    )
    assert sum(name == "description" for name, _ in result) == count


@pytest.mark.parametrize("kind", ["module", "tool"])
def test_optional_fields_and_type(kind):
    """Empty optional values are skipped and type is always Software."""
    data = {
        "title": "Example",
        "type": kind,
        "identifier": None,
        "summary": "",
        "description": " \n",
        "tags": [None, "", " "],
        "tasks": None,
        "categories": [],
        "links": {"self": "", "zenodo_doi": None},
        "dates": {"created": None, "updated": {"ignored": True}},
    }
    assert elements(oaidc.generate_mapping(data)) == [
        ("title", "Example"),
        ("type", "Software"),
    ]
    assert elements(
        oaidc.generate_mapping({"title": "Example", "links": None, "dates": None})
    ) == [("title", "Example"), ("type", "Software")]


@pytest.mark.parametrize(
    "data, path",
    [
        ([], "metadata"),
        ({}, "title"),
        ({"title": " "}, "title"),
        ({"title": 1}, "title"),
        ({"title": "bad\x00text"}, "title"),
        ({"summary": []}, "summary"),
        ({"description": False}, "description"),
        ({"identifier": {}}, "identifier"),
        ({"author": "Author1"}, "author"),
        ({"author": [123]}, "author[0]"),
        ({"tags": "tag"}, "tags"),
        ({"tasks": [1]}, "tasks[0]"),
        ({"categories": {}}, "categories"),
        ({"links": []}, "links"),
        ({"links": {"self": []}}, "links.self"),
        ({"links": {"zenodo_doi": 1}}, "links.zenodo_doi"),
        ({"dates": []}, "dates"),
        ({"dates": {"created": 2026}}, "dates.created"),
    ],
)
def test_invalid_fields(data, path):
    """Invalid mapped field types report a useful field path."""
    if isinstance(data, dict) and data and "title" not in data:
        data = {"title": "Example", **data}
    with pytest.raises(exceptions.InvalidMappingError) as error:
        oaidc.generate_mapping(data)
    assert path in str(error.value)


def test_identifiers_are_not_inferred_or_deduplicated():
    """Identifiers come only from explicit identifier fields."""
    data = {"title": "Example", "links": {"self": "urn:example:model"}}
    assert not any(
        name == "identifier" for name, _ in elements(oaidc.generate_mapping(data))
    )
    data["identifier"] = "urn:example:model"
    data["links"]["zenodo_doi"] = "urn:example:model"
    assert [
        value
        for name, value in elements(oaidc.generate_mapping(data))
        if name == "identifier"
    ] == ["urn:example:model"] * 2


def test_proposed_v3_example():
    """Map the proposed example without requiring V3 schema registration."""
    path = pathlib.Path(__file__).parent.parent / "assets/examples/sample-v3.mods.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    result = elements(oaidc.generate_mapping(data))
    assert result[0] == ("title", data["title"])
    assert result[-1] == ("type", "Software")
    assert ("identifier", data["identifier"]) in result
    assert [value for name, value in result if name == "creator"] == data["author"]
    cli_result = runner.invoke(
        cli.app,
        [
            "map",
            "oai_dc",
            str(path),
            "--output-format",
            "xml",
            "--metadata-version",
            "3.0.0",
        ],
    )
    assert cli_result.exit_code == 2
    assert "Error" in cli_result.stderr


@pytest.mark.parametrize("authors", [None, [], [None, "", "  "]])
def test_empty_authors(authors):
    """Omit empty optional author values."""
    result = elements(oaidc.generate_mapping({"title": "Example", "author": authors}))
    assert result == [("title", "Example"), ("type", "Software")]


@pytest.fixture
def valid_dc_metadata():
    """Provide complete metadata accepted by the shared CLI schema validator."""
    return json.loads(
        json.dumps(generate.generate(metadata.get_latest_schema(), sample_values=True))
    )


def test_registered_profile(dc_metadata):
    """Registry and compatibility API emit the same XML, including V3 fields."""
    profile = registry.get_profile("oai_dc")
    assert isinstance(profile, base.Profile)
    assert profile.output_formats == (base.SupportedOutputFormats.xml,)
    document = profile.to_jsonld(dc_metadata, metadata.MetadataVersions.V2)
    assert document["@context"]["dc"] == oaidc.DC
    assert document["dc:creator"] == [
        {"@value": author} for author in dc_metadata["author"]
    ]
    assert base.generate_mapping(
        profile, "ai4os", dc_metadata, "xml"
    ) == oaidc.generate_mapping(dc_metadata)
    with pytest.raises(exceptions.InvalidMappingError):
        profile.serialize(document, base.SupportedOutputFormats.jsonld)


@pytest.mark.parametrize("file_format", ["json", "yaml"])
@pytest.mark.parametrize("output_file", [False, True])
def test_cli_mapping(valid_dc_metadata, tmp_path, file_format, output_file):
    """Use shared schema validation and explicit XML with JSON or YAML input."""
    source = tmp_path / f"metadata.{file_format}"
    source.write_text(
        (
            json.dumps(valid_dc_metadata)
            if file_format == "json"
            else yaml.safe_dump(valid_dc_metadata)
        ),
        encoding="utf-8",
    )
    args = ["map", "oai_dc", str(source), "--output-format", "xml"]
    target = tmp_path / "metadata.xml"
    if output_file:
        args += ["-o", str(target)]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    xml = target.read_text(encoding="utf-8") if output_file else result.stdout
    if output_file:
        assert not result.stdout
    assert elements(xml) == elements(oaidc.generate_mapping(valid_dc_metadata))


@pytest.mark.parametrize(
    "content, code", [('{"title":', 4), ("[]", 1), ("{}", 1), ('{"title": 123}', 1)]
)
def test_cli_invalid_input_preserves_output(tmp_path, content, code):
    """Invalid input never opens the destination, using shared CLI exit codes."""
    source = tmp_path / "invalid.json"
    source.write_text(content)
    target = tmp_path / "existing.xml"
    target.write_text("keep me")
    result = runner.invoke(
        cli.app,
        ["map", "oai_dc", str(source), "--output-format", "xml", "-o", str(target)],
    )
    assert result.exit_code == code, result.output
    assert "Error" in result.stderr
    assert not result.stdout
    assert target.read_text() == "keep me"


def test_cli_missing_file(tmp_path):
    """Missing input uses the shared CLI unexpected-error exit code."""
    result = runner.invoke(
        cli.app,
        ["map", "oai_dc", str(tmp_path / "missing.json"), "--output-format", "xml"],
    )
    assert result.exit_code == 4
    assert "Error" in result.stderr


def test_cli_invalid_format(tmp_path, valid_dc_metadata):
    """A globally known format is rejected when unsupported by this profile."""
    source = tmp_path / "metadata.json"
    source.write_text(json.dumps(valid_dc_metadata))
    result = runner.invoke(
        cli.app, ["map", "oai_dc", str(source), "--output-format", "jsonld"]
    )
    assert result.exit_code == 1
    assert "not supported" in result.stderr


def test_cli_io_errors(tmp_path, valid_dc_metadata):
    """Input and output I/O failures use the shared CLI error path."""
    source = tmp_path / "metadata.json"
    source.write_text(json.dumps(valid_dc_metadata))
    for args in (
        [str(tmp_path)],
        [str(source), "-o", str(tmp_path)],
        [str(source), "-o", str(tmp_path / "missing" / "out.xml")],
    ):
        result = runner.invoke(
            cli.app, ["map", "oai_dc", *args, "--output-format", "xml"]
        )
        assert result.exit_code == 4
        assert "Error" in result.stderr


def test_cli_mapping_error_preserves_output(tmp_path, valid_dc_metadata):
    """XML-specific validation runs before writing any destination content."""
    valid_dc_metadata["title"] = "Invalid\x00title"
    source = tmp_path / "metadata.json"
    source.write_text(json.dumps(valid_dc_metadata))
    target = tmp_path / "existing.xml"
    target.write_text("keep me")
    result = runner.invoke(
        cli.app,
        ["map", "oai_dc", str(source), "--output-format", "xml", "-o", str(target)],
    )
    assert result.exit_code == 1
    assert "invalid XML" in result.stderr
    assert target.read_text() == "keep me"


@pytest.mark.parametrize("authors", [None, [], ["Alice", "Bob"]])
def test_creator_with_or_without_authors(authors):
    """Export creator once, independently of the optional author list."""
    data = {"title": "Example", "creator": "AI4OS & partners"}
    if authors is not None:
        data["author"] = authors
    result = elements(oaidc.generate_mapping(data))
    assert [value for name, value in result if name == "creator"] == [
        *(authors or []),
        data["creator"],
    ]


@pytest.mark.parametrize("creator", [None, "", "  "])
def test_empty_creator(creator):
    """Omit an absent or blank creator without dropping authors."""
    data = {"title": "Example", "author": ["Alice"], "creator": creator}
    result = elements(oaidc.generate_mapping(data))
    assert [value for name, value in result if name == "creator"] == ["Alice"]


def test_invalid_creator():
    """Validate creator even when authors are absent."""
    with pytest.raises(exceptions.InvalidMappingError, match="creator"):
        oaidc.generate_mapping({"title": "Example", "creator": 123})


@pytest.mark.parametrize("authors", [[], ["Alice", "Bob"]])
@pytest.mark.parametrize(
    "creators", [[], ["AI4EOSC"], ["IFCA & CSIC", "日本語", "IFCA & CSIC"]]
)
def test_multiple_creators(authors, creators):
    """Preserve every creator once per occurrence, after the authors."""
    result = elements(
        oaidc.generate_mapping(
            {"title": "Example", "author": authors, "creator": creators}
        )
    )
    assert [value for name, value in result if name == "creator"] == authors + creators


@pytest.mark.parametrize("creator", [[123], ["Valid", {}], {"name": "IFCA"}])
def test_invalid_creator_values(creator):
    """Reject non-string creator values."""
    with pytest.raises(exceptions.InvalidMappingError, match="creator"):
        oaidc.generate_mapping({"title": "Example", "creator": creator})


@pytest.mark.parametrize("creator", ["IFCA", [], ["IFCA", "AI4EOSC"]])
def test_cli_creator_forms(valid_dc_metadata, tmp_path, creator):
    """Accept both creator forms through full schema validation and XML output."""
    valid_dc_metadata["creator"] = creator
    valid_dc_metadata["author"] = ["Alice", "Bob"]
    source = tmp_path / "metadata.json"
    source.write_text(json.dumps(valid_dc_metadata))
    result = runner.invoke(
        cli.app, ["map", "oai_dc", str(source), "--output-format", "xml"]
    )
    assert result.exit_code == 0, result.output
    expected = [creator] if isinstance(creator, str) else creator
    assert [value for name, value in elements(result.stdout) if name == "creator"] == [
        "Alice",
        "Bob",
        *expected,
    ]


@pytest.mark.parametrize("creator", [123, {}, ["IFCA", 123]])
def test_cli_rejects_invalid_creators(valid_dc_metadata, tmp_path, creator):
    """Reject invalid creator types at the schema boundary."""
    valid_dc_metadata["creator"] = creator
    source = tmp_path / "metadata.json"
    source.write_text(json.dumps(valid_dc_metadata))
    result = runner.invoke(
        cli.app, ["map", "oai_dc", str(source), "--output-format", "xml"]
    )
    assert result.exit_code == 1, result.output
