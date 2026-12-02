"""Unit tests for the MLDCAT-AP -> AI4 reverse mapping (to_ai4)."""

import copy

import pytest

from ai4_metadata import exceptions
from ai4_metadata import metadata
from ai4_metadata import validate
from ai4_metadata.mapping.profiles import mldcatap


def test_to_ai4_round_trip(valid_instances):
    """Test that to_ai4 is the inverse of to_jsonld for our own output."""
    for instance in valid_instances:
        document = mldcatap.PROFILE.to_jsonld(instance, metadata.MetadataVersions.V2)
        back = mldcatap.PROFILE.to_ai4(document)
        assert back == instance


def test_to_ai4_result_is_valid_ai4(valid_instances):
    """Test that the decoded document is valid AI4 metadata."""
    schema = metadata.get_schema(metadata.MetadataVersions.V2)
    for instance in valid_instances:
        document = mldcatap.PROFILE.to_jsonld(instance, metadata.MetadataVersions.V2)
        back = mldcatap.PROFILE.to_ai4(document)
        validate.validate_json(back, schema)


def test_to_ai4_rejects_non_mldcat():
    """Test that a document that is not MLDCAT-AP is rejected."""
    for bad_context in (None, "https://example.org/other-context", {"foo": "bar"}):
        document = {"title": "x", "links": {"source_code": {"uri": "u"}}}
        if bad_context is not None:
            document["@context"] = bad_context
        with pytest.raises(exceptions.InvalidMappingError):
            mldcatap.PROFILE.to_ai4(document)


def test_to_ai4_requires_source_code():
    """Test that a document without links.source_code is rejected."""
    document = {
        "@context": "https://example.org/mldcat-ap-context.jsonld",
        "title": "x",
        "links": {"docker_image": {"uri": "https://hub.docker.com/r/x"}},
    }
    with pytest.raises(exceptions.InvalidMappingError):
        mldcatap.PROFILE.to_ai4(document)


def test_to_ai4_keeps_self_when_present():
    """Test that a document whose uri came from links.self keeps it on decode."""
    instance = {
        "metadata_version": "2.3.0",
        "title": "t",
        "summary": "s",
        "description": "d",
        "links": {
            "self": "https://example.org/metadata",
            "source_code": "https://example.org/code",
        },
        "libraries": ["TensorFlow"],
        "tasks": ["Classification"],
        "categories": ["AI4 inference"],
        "tags": ["a"],
        "dates": {"created": "2024-01-01", "updated": "2024-01-02"},
    }
    document = mldcatap.PROFILE.to_jsonld(instance, metadata.MetadataVersions.V2)
    assert document["uri"] == "https://example.org/metadata"
    back = mldcatap.PROFILE.to_ai4(document)
    assert back == instance
    assert back["links"]["self"] == "https://example.org/metadata"


def test_to_ai4_decodes_encoded_fields():
    """Test that encoded links, vocabularies and license are decoded back."""
    instance = {
        "metadata_version": "2.3.0",
        "title": "t",
        "summary": "s",
        "description": "d",
        "links": {
            "self": "https://example.org/metadata",
            "source_code": "https://example.org/code",
            "docker_image": "https://hub.docker.com/r/x",
            "dataset": "https://example.org/data",
        },
        "license": "Apache-2.0",
        "libraries": ["TensorFlow", "Keras"],
        "tasks": ["Computer Vision"],
        "categories": ["AI4 pre trained"],
        "tags": ["a", "b"],
        "dates": {"created": "2024-01-01", "updated": "2024-01-02"},
    }
    document = mldcatap.PROFILE.to_jsonld(instance, metadata.MetadataVersions.V2)
    # sanity: the forward mapping really re-encoded these fields
    assert document["links"]["source_code"] == {
        "uri": "https://example.org/code",
        "type": "Repository",
        "title": "Source code",
    }
    assert document["libraries"][0]["type"] == "Library"
    assert document["license"]["type"] == "LicenseDocument"

    back = mldcatap.PROFILE.to_ai4(document)
    assert back == instance


def test_to_ai4_does_not_modify_input():
    """Test that to_ai4 does not modify the input document."""
    instance = {
        "metadata_version": "2.3.0",
        "title": "t",
        "summary": "s",
        "description": "d",
        "links": {"source_code": "https://example.org/code"},
        "libraries": ["TensorFlow"],
        "tasks": ["Classification"],
        "categories": ["AI4 inference"],
        "tags": ["a"],
        "dates": {"created": "2024-01-01", "updated": "2024-01-02"},
    }
    document = mldcatap.PROFILE.to_jsonld(instance, metadata.MetadataVersions.V2)
    original = copy.deepcopy(document)
    mldcatap.PROFILE.to_ai4(document)
    assert document == original


def test_to_ai4_invalid_entry_title():
    """Test that an encoded entry without a title is rejected."""
    document = {
        "@context": "https://example.org/mldcat-ap-context.jsonld",
        "title": "t",
        "links": {"source_code": {"uri": "https://example.org/code"}},
        "libraries": [{"uri": "no-title-here"}],
    }
    with pytest.raises(exceptions.InvalidMappingError):
        mldcatap.PROFILE.to_ai4(document)
