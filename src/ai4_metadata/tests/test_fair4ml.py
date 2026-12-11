"""Unit tests for the fair4ml profile module."""

import json

import pyld
import pytest
import rdflib
import requests

from ai4_metadata import exceptions
from ai4_metadata import metadata
from ai4_metadata.mapping.profiles import fair4ml


def test_correct_metadata_versions_and_mappings():
    """Test that all metadata versions have a mapping."""
    for v in metadata.MetadataVersions:
        if v == metadata.MetadataVersions.V1:
            continue
        assert (
            fair4ml.get_context_for_version(v) == fair4ml.FAIR4ML_CONTEXT_URL
        ), f"Wrong context for version {v}."


def test_incorrect_metadata_version():
    """Test that an exception is raised when the metadata version is not supported."""
    with pytest.raises(exceptions.InvalidMetadataVersionError):
        fair4ml.get_context_for_version(metadata.MetadataVersions.V1)


def test_context_is_valid_json():
    """Test that the context is a valid JSON-LD document.

    This test downloads the context file and checks that it is a valid JSON document,
    and that the content-type is application/ld+json.
    """
    response = requests.get(
        fair4ml.FAIR4ML_CONTEXT_URL, headers={"Accept": "application/ld+json"}
    )
    assert response.status_code == 200
    remote = response.json()
    assert "application/ld+json" in response.headers["Content-Type"]
    assert pyld.jsonld.expand(remote) is not None


def test_bundled_context_matches_remote():
    """Test that the bundled context is equivalent to the remote one."""
    local = json.loads(fair4ml._LOCAL_CONTEXTS[fair4ml.FAIR4ML_CONTEXT_URL].read_text())
    remote = requests.get(
        fair4ml.FAIR4ML_CONTEXT_URL, headers={"Accept": "application/ld+json"}
    ).json()
    g_local = rdflib.Graph().parse(data=json.dumps(local), format="json-ld")
    g_remote = rdflib.Graph().parse(data=json.dumps(remote), format="json-ld")
    assert g_local.isomorphic(g_remote)


def test_generate_jsonld_mapping(valid_instances):
    """Test the generation of a mapping file in JSON-LD."""
    profile = fair4ml.SupportedInputProfiles.ai4os
    for instance in valid_instances:
        mapping = fair4ml.generate_mapping(
            profile, instance, fair4ml.SupportedOutputFormats.jsonld
        )
        assert mapping is not None
        assert isinstance(mapping, str)
        jsonld = json.loads(mapping)
        assert pyld.jsonld.expand(jsonld) is not None


def test_generate_rdf_mapping(valid_instances):
    """Test the generation of a mapping file in RDF."""
    profile = fair4ml.SupportedInputProfiles.ai4os
    g = rdflib.Graph()
    for instance in valid_instances:
        mapping = fair4ml.generate_mapping(
            profile, instance, fair4ml.SupportedOutputFormats.ttl
        )
        assert mapping is not None
        assert isinstance(mapping, str)
        assert g.parse(data=mapping, format="ttl") is not None


def test_invalid_mapping():
    """Test that an exception is raised when an invalid profile is provided."""
    with pytest.raises(exceptions.InvalidMappingError):
        fair4ml.generate_mapping(
            "invalid_profile", {}, fair4ml.SupportedOutputFormats.jsonld
        )


def test_invalid_output_format(valid_instances):
    """Test that an exception is raised when an invalid output format is provided."""
    with pytest.raises(exceptions.InvalidMappingError):
        fair4ml.generate_mapping(
            fair4ml.SupportedInputProfiles.ai4os, valid_instances[0], "invalid_format"
        )


def test_profile_to_jsonld(valid_instances):
    """Test that the profile maps AI4 metadata into a JSON-LD document."""
    version = metadata.MetadataVersions.V2
    for instance in valid_instances:
        document = fair4ml.PROFILE.to_jsonld(instance, version)
        assert document["@context"] == fair4ml.get_context_for_version(version)
        assert document["@type"] == "MLModel"


def test_profile_maps_basic_fields(valid_instances):
    """Test that the basic fields of the metadata are mapped to FAIR4ML terms."""
    version = metadata.MetadataVersions.V2
    for instance in valid_instances:
        document = fair4ml.PROFILE.to_jsonld(instance, version)
        assert document["name"] == instance["title"]
        assert document["codeRepository"] == instance["links"]["source_code"]
        assert "title" not in document
        assert "summary" not in document
        assert document["keywords"] == " ".join(instance["tags"])


def test_profile_maps_optional_fields():
    """Test that the optional fields of the metadata are mapped to FAIR4ML terms."""
    instance = {
        "metadata_version": "2.3.0",
        "title": "Test model",
        "summary": "Test summary",
        "description": "Test description",
        "doi": "10.5281/zenodo.1234567",
        "license": "MIT",
        "links": {
            "source_code": "https://example.org/code",
            "citation": "https://example.org/citation.cff",
            "docker_image": "https://example.org/docker",
            "weights": "https://example.org/weights",
            "dataset": "https://example.org/dataset",
            "base_model": "https://example.org/base_model",
        },
        "dates": {"created": "2020-01-01", "updated": "2021-01-01"},
        "libraries": ["PyTorch"],
        "tasks": ["Classification"],
        "data-type": ["Tabular"],
        "tags": ["test"],
        "categories": ["AI4 inference"],
        "resources": {"inference": {"memory_MB": 8000, "gpu": 1, "cpu": 2}},
    }
    document = fair4ml.PROFILE.to_jsonld(instance, metadata.MetadataVersions.V2)
    assert document["description"] == "Test summary\nTest description"
    assert document["license"] == {"@id": "MIT"}
    assert document["referencePublication"] == {
        "@id": "https://example.org/citation.cff"
    }
    assert document["distribution"] == [
        "https://example.org/docker",
        "https://example.org/weights",
    ]
    assert document["trainedOn"] == {"@id": "https://example.org/dataset"}
    assert document["fineTunedFrom"] == {"@id": "https://example.org/base_model"}
    assert document["dateCreated"] == {
        "@value": "2020-01-01",
        "@type": "http://schema.org/Date",
    }
    assert document["softwareRequirements"] == ["PyTorch"]
    assert document["mlTask"] == ["Classification"]
    assert document["modelCategory"] == ["Tabular"]
    assert document["memoryRequirements"] == "8000 MB"
    assert document["processorRequirements"] == {"gpu": 1, "cpu": 2}


def test_profile_does_not_modify_input(valid_instances):
    """Test that the profile does not modify the input metadata."""
    for instance in valid_instances:
        original = json.loads(json.dumps(instance))
        fair4ml.PROFILE.to_jsonld(instance, metadata.MetadataVersions.V2)
        assert instance == original


def test_profile_local_contexts_exist():
    """Test that all the FAIR4ML bundled contexts exist."""
    for url, path in fair4ml.PROFILE.local_contexts.items():
        assert path.is_file(), f"Missing bundled context for {url}"


def test_profile_shacl_not_supported():
    """Test that SHACL validation is not available for the FAIR4ML profile."""
    with pytest.raises(exceptions.InvalidMappingError):
        fair4ml.PROFILE.validate_shacl({})
