"""Map AI4OS metadata to OAI Dublin Core XML."""

from typing import Optional

# Only construct and serialize XML; never parse external XML data.
from xml.etree import ElementTree  # nosec B405

from ai4_metadata import exceptions, metadata
from ai4_metadata.mapping.profiles import base

OAI_DC = "http://www.openarchives.org/OAI/2.0/oai_dc/"
DC = "http://purl.org/dc/elements/1.1/"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
SCHEMA_LOCATION = f"{OAI_DC} http://www.openarchives.org/OAI/2.0/oai_dc.xsd"

SupportedOutputFormats = base.SupportedOutputFormats


def _text(value: object, path: str) -> Optional[str]:
    """Read optional text without normalizing its content."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise exceptions.InvalidMappingError(f"{path}: expected a string")
    if not value.strip():
        return None
    if any(
        not (
            char in "\t\n\r"
            or 0x20 <= ord(char) <= 0xD7FF
            or 0xE000 <= ord(char) <= 0xFFFD
            or 0x10000 <= ord(char) <= 0x10FFFF
        )
        for char in value
    ):
        raise exceptions.InvalidMappingError(f"{path}: invalid XML 1.0 character")
    return value


def _object(value: object, path: str) -> dict:
    """Read an optional object."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise exceptions.InvalidMappingError(f"{path}: expected an object")
    return value


class OAIDCProfile(base.Profile):
    """Dublin Core literals rendered as an OAI DC XML document."""

    name = "oai_dc"
    description = "Map AI4OS metadata to OAI Dublin Core XML."
    output_formats = (SupportedOutputFormats.xml,)
    local_contexts = {}
    shapes_file = None

    def to_jsonld(
        self, from_metadata: dict, metadata_version: metadata.MetadataVersions
    ) -> dict:
        """Map supported fields without requiring a registered input schema."""
        return _to_jsonld(from_metadata)

    def serialize(self, document: dict, to_format: SupportedOutputFormats) -> str:
        """Render OAI DC XML, preserving literal order and repetitions."""
        if to_format != SupportedOutputFormats.xml:
            raise exceptions.InvalidMappingError(
                msg=f"output format `{to_format}` not supported for "
                f"`{self.name}` profile."
            )
        ElementTree.register_namespace("oai_dc", OAI_DC)
        ElementTree.register_namespace("dc", DC)
        ElementTree.register_namespace("xsi", XSI)
        root = ElementTree.Element(
            f"{{{OAI_DC}}}dc", {f"{{{XSI}}}schemaLocation": SCHEMA_LOCATION}
        )
        for field, values in document.items():
            if field == "@context":
                continue
            for value in values:
                ElementTree.SubElement(
                    root, f"{{{DC}}}{field.removeprefix('dc:')}"
                ).text = value["@value"]
        return ElementTree.tostring(
            root, encoding="utf-8", xml_declaration=True
        ).decode("utf-8")


PROFILE = OAIDCProfile()


def generate_mapping(from_metadata: dict) -> str:
    """Keep the original Python API for catalog consumers such as PAPI.

    Only mapped fields are validated. Full schema validation belongs to the CLI
    or the caller, so proposed V3 metadata can still be converted directly.
    """
    return base.generate_mapping(
        profile=PROFILE,
        from_profile=base.SupportedInputProfiles.ai4os,
        from_metadata=from_metadata,
        to_format=SupportedOutputFormats.xml,
    )


def _to_jsonld(from_metadata: dict) -> dict:
    """Build the literal document used by the profile serializer."""
    if not isinstance(from_metadata, dict):
        raise exceptions.InvalidMappingError("metadata: expected an object")

    title = _text(from_metadata.get("title"), "title")
    if title is None:
        raise exceptions.InvalidMappingError("title: a nonblank string is required")

    document: dict = {"@context": {"dc": DC}}

    def add(name: str, value: Optional[str]) -> None:
        if value is not None:
            document.setdefault(f"dc:{name}", []).append({"@value": value})

    add("title", title)
    authors = from_metadata.get("author")
    if authors is not None:
        if not isinstance(authors, list):
            raise exceptions.InvalidMappingError("author: expected a list of strings")
        for index, author in enumerate(authors):
            add("creator", _text(author, f"author[{index}]"))
    creators = from_metadata.get("creator")
    if not isinstance(creators, list):
        creators = [creators]
    for index, creator in enumerate(creators):
        add("creator", _text(creator, f"creator[{index}]"))

    descriptions = set()
    for field in ("summary", "description"):
        value = _text(from_metadata.get(field), field)
        if value is not None and value not in descriptions:
            add("description", value)
            descriptions.add(value)

    for field in ("tags", "tasks", "categories"):
        values = from_metadata.get(field)
        if values is None:
            continue
        if not isinstance(values, list):
            raise exceptions.InvalidMappingError(f"{field}: expected a list of strings")
        for index, value in enumerate(values):
            add("subject", _text(value, f"{field}[{index}]"))

    add("identifier", _text(from_metadata.get("identifier"), "identifier"))
    links = _object(from_metadata.get("links"), "links")
    add("identifier", _text(links.get("zenodo_doi"), "links.zenodo_doi"))
    for key, value in links.items():
        if key != "zenodo_doi":
            add("relation", _text(value, f"links.{key}"))

    dates = _object(from_metadata.get("dates"), "dates")
    add("date", _text(dates.get("created"), "dates.created"))
    add("type", "Software")
    return document
