# AI4 Metadata utilities

[![GitHub license](https://img.shields.io/github/license/ai4os/ai4-metadata.svg)](https://github.com/ai4os/ai4-metadata/blob/master/LICENSE)
[![GitHub release](https://img.shields.io/github/release/ai4os/ai4-metadata.svg)](https://github.com/ai4os/ai4-metadata/releases)
[![PyPI](https://img.shields.io/pypi/v/ai4-metadata.svg)](https://pypi.python.org/pypi/ai4-metadata)
[![Python versions](https://img.shields.io/pypi/pyversions/ai4-metadata.svg)](https://pypi.python.org/pypi/ai4-metadata)

[![DOI](https://zenodo.org/badge/721337407.svg)](https://zenodo.org/doi/10.5281/zenodo.13343453)

Metadata utilities for the AI4OS hub data science applications.

The AI4OS hub data science applications use metadata to describe the data
sources, models, and other resources. The metadata is used to validate the
resources and to provide information to the users.

## Installation

The metadata utilities can be installed using pip:

    $ pip install ai4-metadata

## Usage

The AI4 metadata utilities can be invoked from the command line. The utilities
provide commands to validate and migrate the metadata files.

    $ ai4-metadata --help

### Metadata validation

The metadata utilities provide a subcommand `ai4-metadata validate` that can be
used to validate the metadata files. The CLI tool accepts the metadata files as
input parameters.

    $ ai4-metadata validate src/assets/examples/sample-v2.mods.json
    ╭─ Success ──────────────────────────────────────────────────────────────────╮
    │ 'src/assets/examples/sample-v2.mods.json' is valid for version 2.0.0       │
    ╰────────────────────────────────────────────────────────────────────────────╯

Different metadata versions can be specified, either by using the
`--metadata-version` or by providing the metadata schema file. The following
two executions are equivalent:

    $ ai4-metadata validate --metadata-version 2.0.0 src/assets/examples/sample-v2.mods.json
    ╭─ Success ──────────────────────────────────────────────────────────────────╮
    │ 'src/assets/examples/sample-v2.mods.json' is valid for version 2.0.0       │
    ╰────────────────────────────────────────────────────────────────────────────╯
    $ ai4-metadata validate --schema schemata/ai4-apps-v2.0.0.json src/assets/examples/sample-v2.mods.json
    ╭─ Success ──────────────────────────────────────────────────────────────────╮
    │ 'src/assets/examples/sample-v2.mods.json' is valid for version 2.0.0       │
    ╰────────────────────────────────────────────────────────────────────────────╯
    $ ai4-metadata validate --metadata-version 1.0.0 src/assets/examples/sample-v2.mods.json
    ╭─ Error ────────────────────────────────────────────────────────────────────╮
    │ Error validating instance 'src/assets/examples/sample-v2.mods.json':       │
    │ 'date_creation' is a required property                                     │
    ╰────────────────────────────────────────────────────────────────────────────╯

Metadata files can be present in either JSON or YAML format. The metadata
utilities will automatically detect the format.

    $ ai4-metadata validate src/assets/examples/sample-v2.mods.yaml
    ╭─ Success ──────────────────────────────────────────────────────────────────╮
    │ 'src/assets/examples/sample-v2.mods.yaml' is valid for version 2.0.0       │
    ╰────────────────────────────────────────────────────────────────────────────╯
    $ ai4-metadata validate src/assets/examples/sample-v2.mods.json
    ╭─ Success ──────────────────────────────────────────────────────────────────╮
    │ 'src/assets/examples/sample-v2.mods.json' is valid for version 2.0.0       │
    ╰────────────────────────────────────────────────────────────────────────────╯

### Metadata mapping between different profiles and formats

The metadata utilities provide a subcommand `ai4-metadata map` that can be used
to map the `ai4` metadata into different metadata profiles and different output
serialization formats. The supported profiles and formats are detailed below.

#### MLDCAT-AP profile

We support the [MLDCAT-AP](https://semiceu.github.io/MLDCAT-AP/) profile
developed by the [SEMIC](https://interoperable-europe.ec.europa.eu/collection/semic-support-centre)
support centre. The MLDCAT-AP profile is a metadata profile aimed to extend the
use of [DCAT Aplication Profile](https://interoperable-europe.ec.europa.eu/collection/semic-support-centre/solution/dcat-application-profile-data-portals-europe)
for data portals in Europe.

In order to map the `ai4` metadata into the MLDCAT-AP profile you can use the
`ai4-metadata map mldcat-ap` subcommand. The input metadata file must be in the
`ai4` metadata format (YAML or JSON). You can specify what format the metadata
should be rendered into: JSON-LD (`jsonld`), RDF Turtle (`ttl`), or RDF/XML (`xml`).

    $ ai4-metadata map mldcat-ap src/ai4_metadata/assets/examples/sample-v2.mods.json --output-format jsonld --output sample-v2.mldcat.jsonld
    $ ai4-metadata map mldcat-ap src/ai4_metadata/assets/examples/sample-v2.mods.json --output-format ttl --output sample-v2.mldcat.ttl
    $ ai4-metadata map mldcat-ap src/ai4_metadata/assets/examples/sample-v2.mods.json --output-format xml --output sample-v2.mldcat.xml

The JSON-LD contexts needed to render the RDF output are bundled with the
package, so no network access is needed.

#### SHACL validation (optional)

The generated mapping can be validated against the official
[MLDCAT-AP 2.1.0 SHACL shapes](https://semiceu.github.io/MLDCAT-AP/releases/2.1.0/),
which are bundled with the package. This requires the optional `shacl` extra,
which installs [pySHACL](https://github.com/RDFLib/pySHACL):

    $ pip install 'ai4-metadata[shacl]'

Then, use the `--shacl` option when mapping:

    $ ai4-metadata map mldcat-ap src/ai4_metadata/assets/examples/sample-v2.mods.json --output-format ttl --shacl

If the mapping does not conform to the shapes, the SHACL validation report is
printed, nothing is written and the command exits with code `1`. If the `shacl`
extra is not installed, the command exits with code `5`.

The same validation is available from Python:

```python
from ai4_metadata import metadata, utils
from ai4_metadata.mapping import registry

profile = registry.get_profile("mldcat-ap")
document = profile.to_jsonld(
    utils.load_file("sample-v2.mods.json"), metadata.MetadataVersions.V2
)
report = profile.validate_shacl(document)
print(report.conforms)
print(report.text)
```

#### FAIR4ML profile

We also support the [FAIR4ML](https://w3id.org/fair4ml) profile defined by the
[RDA FAIR4ML Task Force](https://www.rdahub.org/fair4ml/). FAIR4ML is a JSON-LD
profile that describes machine learning models in a FAIR way, and is meant to be
consumed by tools such as [FAIR4ML-Score](https://w3id.org/fair4ml/score).

In order to map the `ai4` metadata into the FAIR4ML profile you can use the
`ai4-metadata map fair4ml` subcommand. The input metadata file must be in the
`ai4` metadata format (YAML or JSON). You can specify what format the metadata
should be rendered into, either JSON-LD (`jsonld`) or RDF Turtle (`ttl`):

    $ ai4-metadata map fair4ml src/ai4_metadata/assets/examples/sample-v2.mods.json --output-format jsonld --output sample-v2.fair4ml.jsonld
    $ ai4-metadata map fair4ml src/ai4_metadata/assets/examples/sample-v2.mods.json --output-format ttl --output sample-v2.fair4ml.ttl

As with the MLDCAT-AP profile, the JSON-LD context needed to render the RDF
output is bundled with the package, so no network access is needed.

#### OAI Dublin Core profile

The `oai_dc` profile exports standalone OAI Dublin Core XML:

    $ ai4-metadata map oai_dc src/ai4_metadata/assets/examples/sample-v2.mods.json --output-format xml --output sample-v2.oai_dc.xml

The CLI validates the complete input against a supported AI4OS schema (currently
V1/V2). The Python function `oaidc.generate_mapping(from_metadata=...)` validates
only mapped fields, preserving support for catalog metadata and proposed V3 fields.
The profile is available through `registry.get_profile("oai_dc")` and supports XML
only. Its XML is an `oai_dc:dc` document, distinct from MLDCAT-AP RDF/XML.

### Metadata migration

The metadata utilities provide a subcommand `ai4-metadata migrate` that can be
used to migrate the metadata files from V1 to latest V2. To save the output,
use the `--output` option.

    $ ai4-metadata migrate --output sample-v2.mods.json src/assets/examples/sample-v1.mods.json
    ╭─ Success ──────────────────────────────────────────────────────────────────╮
    │ V1 metadata 'src/assets/examples/sample-v1.mods.json' migrated to version  │
    │ MetadataVersions.V2 and stored in 'sample-v2.mods.json'                    │
    ╰────────────────────────────────────────────────────────────────────────────╯

Please review the changes, as the metadata migration is not complete, and
manual steps are needed.

## Acknowledgements

<img width=300 align="left" src="https://raw.githubusercontent.com/AI4EOSC/.github/ai4eosc/profile/EN-Funded.jpg" alt="Funded by the European Union" />

This project has received funding from the European Union’s Horizon Research and Innovation programme under the following Grant Agreements:

- [101058593](https://cordis.europa.eu/project/id/101058593) — AI4EOSC, *Artificial Intelligence for the European Open Science Cloud*.
- [101292610](https://cordis.europa.eu/project/id/101292610) — FLUID-AI4EOSC, *FAIR Liquidity Unifying Interoperable Data and AI*.
