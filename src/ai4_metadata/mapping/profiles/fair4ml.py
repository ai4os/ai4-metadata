"""Module to generate mappings from AI4OS metadata to FAIR4ML."""

import copy
import pathlib

from ai4_metadata import exceptions
from ai4_metadata import metadata
from ai4_metadata.mapping.profiles import base

MetadataVersions = metadata.MetadataVersions

# NOTE(aloga): only the latest FAIR4ML context is published at the versionless w3id
# (content negotiation returns it as application/ld+json), so the JSON-LD @context
# uses the versionless URI, while the file name keeps the version for clarity.
FAIR4ML_CONTEXT_VERSION = "0.1.0"
FAIR4ML_CONTEXT_URL = "https://w3id.org/fair4ml"

_ASSETS_DIR = pathlib.Path(__file__).parent / "../../assets"
FAIR4ML_CONTEXT_FILE = f"json-ld/fair4ml-{FAIR4ML_CONTEXT_VERSION}.jsonld"

# NOTE(aloga): bundled copy of the FAIR4ML context, so that we can build RDF graphs
# without network access.
_LOCAL_CONTEXTS = {FAIR4ML_CONTEXT_URL: _ASSETS_DIR / FAIR4ML_CONTEXT_FILE}


def get_context_for_version(version: MetadataVersions) -> str:
    """Get the context for a given version."""
    if version == MetadataVersions.V1:
        raise exceptions.InvalidMetadataVersionError(version)
    return FAIR4ML_CONTEXT_URL


# NOTE(aloga): kept as module level names for backwards compatibility.
SupportedInputProfiles = base.SupportedInputProfiles
SupportedOutputFormats = base.SupportedOutputFormats


class FAIR4MLProfile(base.Profile):
    """FAIR4ML output profile."""

    name = "fair4ml"
    description = "Map to the FAIR4ML profile, with different renderings."
    output_formats = (SupportedOutputFormats.jsonld, SupportedOutputFormats.ttl)
    local_contexts = _LOCAL_CONTEXTS
    shapes_file = None

    def to_jsonld(
        self, from_metadata: dict, metadata_version: MetadataVersions
    ) -> dict:
        """Map AI4 metadata into a FAIR4ML JSON-LD document."""
        new_meta = copy.deepcopy(from_metadata)
        new_meta["@context"] = get_context_for_version(metadata_version)
        new_meta["@type"] = "MLModel"

        new_meta["name"] = new_meta.pop("title", "")
        description = new_meta.pop("description", None)
        summary = new_meta.pop("summary", None)
        new_meta["description"] = "\n".join(t for t in (summary, description) if t)

        links = new_meta.pop("links", {})
        source_code = links.pop("source_code", None)
        if source_code:
            new_meta["codeRepository"] = source_code
        reference_publication = links.pop("citation", None)
        if reference_publication:
            new_meta["referencePublication"] = {"@id": reference_publication}
        for link in (
            links.pop("docker_image", None),
            links.pop("weights", None),
        ):
            if link:
                new_meta.setdefault("distribution", []).append(link)
        dataset = links.pop("dataset", None)
        if dataset:
            new_meta["trainedOn"] = {"@id": dataset}
        base_model = links.pop("base_model", None)
        if base_model:
            new_meta["fineTunedFrom"] = {"@id": base_model}

        new_meta["keywords"] = " ".join(new_meta.pop("tags", []))
        for key in ("doi", "license", "inLanguage"):
            if new_meta.get(key):
                new_meta[key] = {"@id": new_meta[key]}

        created = from_metadata.get("dates", {}).get("created")
        if created:
            new_meta["dateCreated"] = {
                "@value": created,
                "@type": "http://schema.org/Date",
            }
        updated = from_metadata.get("dates", {}).get("updated")
        if updated:
            new_meta["dateModified"] = {
                "@value": updated,
                "@type": "http://schema.org/Date",
            }

        if new_meta.get("data-type"):
            new_meta["modelCategory"] = new_meta.pop("data-type")
        if new_meta.get("libraries"):
            new_meta["softwareRequirements"] = new_meta.pop("libraries")
        if new_meta.get("tasks"):
            new_meta["mlTask"] = new_meta.pop("tasks")

        inference = new_meta.pop("resources", {}).get("inference", {})
        memory_mb = inference.get("memory_MB")
        if memory_mb is not None:
            new_meta["memoryRequirements"] = f"{memory_mb} MB"
        if "gpu" in inference or "cpu" in inference:
            new_meta["processorRequirements"] = {
                key: inference[key] for key in ("gpu", "cpu") if key in inference
            }

        return new_meta


PROFILE = FAIR4MLProfile()


def generate_mapping(
    from_profile: SupportedInputProfiles,
    from_metadata: dict,
    to_format: SupportedOutputFormats,
    metadata_version: MetadataVersions = MetadataVersions.V2,
) -> str:
    """Generate a mapping file for a given input and output format."""
    if from_profile not in SupportedInputProfiles.__members__:
        raise exceptions.InvalidMappingError(
            msg=f"input format `{from_profile}` not supported for FAIR4ML profile."
        )

    if to_format not in SupportedOutputFormats.__members__:
        raise exceptions.InvalidMappingError(
            msg=f"output format `{to_format}` not supported for FAIR4ML profile."
        )

    document = PROFILE.to_jsonld(from_metadata, metadata_version)
    return PROFILE.serialize(document, to_format)
