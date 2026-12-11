AI4 Metadata assets
===================

This section contains the different assets that are used in the project and that are not
code.

JSON Schema definition (schemata)
---------------------------------

* `Version 1.0.0 <_static/schemata/ai4-apps-v1.0.0.json>`_ (deprecated)
* `Version 2.0.0 <_static/schemata/ai4-apps-v2.0.0.json>`_
* `Version 2.1.0 <_static/schemata/ai4-apps-v2.1.0.json>`_
* `Version 2.2.0 <_static/schemata/ai4-apps-v2.2.0.json>`_
* `Version 2.3.0 <_static/schemata/ai4-apps-v2.3.0.json>`_

JSON-LD Context definition (contexts)
-------------------------------------

MLDCAT-AP context
*****************

* `Version 2.X.X <_static/json-ld/mldcat-ap-context-2.0.0.jsonld>`_

FAIR4ML context
***************

* `Version 0.1.0 <_static/json-ld/fair4ml-0.1.0.jsonld>`_

Third party assets
------------------

The following assets are copies of the official `MLDCAT-AP
<https://semiceu.github.io/MLDCAT-AP/>`_ release files by `SEMIC
<https://interoperable-europe.ec.europa.eu/collection/semic-support-centre>`_,
taken from the `SEMICeu/MLDCAT-AP <https://github.com/SEMICeu/MLDCAT-AP>`_
repository, and of the official `FAIR4ML <https://w3id.org/fair4ml>`_ release
files, taken from the `RDA-FAIR4ML/FAIR4ML-schema
<https://github.com/RDA-FAIR4ML/FAIR4ML-schema>`_ repository. They are bundled
so that the RDF output (and, for MLDCAT-AP, the SHACL validation) work without
network access.

* `MLDCAT-AP 2.1.0 JSON-LD context <_static/json-ld/semic/mldcat-ap-2.1.0.jsonld>`_,
  a copy of ``releases/2.1.0/context/mldcat-ap.jsonld``, imported by the AI4
  MLDCAT-AP context above.
* `MLDCAT-AP 2.1.0 SHACL shapes <_static/shacl/semic/mldcat-ap-2.1.0-SHACL.ttl>`_,
  a copy of ``releases/2.1.0/shacl/mldcat-ap-SHACL.ttl``, used by the optional
  SHACL validation.
* `FAIR4ML 0.1.0 JSON-LD context <_static/json-ld/fair4ml-0.1.0.jsonld>`_, a copy
  of ``development/fair4ml.jsonld`` from the FAIR4ML-schema repository.
