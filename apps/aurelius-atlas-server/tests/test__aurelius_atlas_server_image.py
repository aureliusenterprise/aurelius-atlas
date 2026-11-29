"""The server's image ships the repository's samples (TKS-07, DD-729): the Dockerfile read as text.

The image itself is built and run by ``nx docker-build`` and the e2e suite; this pins the two lines the tenant
command depends on, so ``samples`` and ``add --sample`` work in any pod of the image.
"""

from pathlib import Path

import pytest

SERVER = Path(__file__).resolve().parents[1]
WORKSPACE = SERVER.parents[1]


@pytest.mark.covers(rules=["TKS-07"])
def test__the_image_holds_the_samples_and_names_their_folder() -> None:
    """The samples of ``data/atlas-sample/`` are copied to ``/application/samples``, which the setting names."""
    lines = [line.strip() for line in (SERVER / "Dockerfile").read_text(encoding="utf-8").splitlines()]

    assert "COPY --chown=root:root --chmod=0755 data/atlas-sample/*.zip ./samples/" in lines
    assert "ENV AURELIUS_ATLAS_SERVER_SAMPLE_DIR=/application/samples" in lines
    assert lines.index("WORKDIR /application") < lines.index(
        "ENV AURELIUS_ATLAS_SERVER_SAMPLE_DIR=/application/samples"
    )
    assert sorted(path.name for path in (WORKSPACE / "data/atlas-sample").glob("*.zip")) == [
        "only_gov_quality.zip",
        "sample_data.zip",
        "small.zip",
    ]
