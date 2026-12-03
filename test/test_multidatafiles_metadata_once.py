import os
import shutil

import numpy as np

import slap2_utils.datafile as datafile_module
from slap2_utils.datafile import DataFile
from slap2_utils.multidatafiles import MultiDataFiles

TEST_DIR = os.path.dirname(__file__)


def _split_recording(tmp_path, n_files=3):
    """Copies of the fixture as the files of one CYCLE-split acquisition."""
    for i in range(n_files):
        shutil.copy(
            os.path.join(TEST_DIR, "testFile.dat"),
            tmp_path / f"rec_DMD1-CYCLE-{i:06d}.dat",
        )
    shutil.copy(os.path.join(TEST_DIR, "testFile.meta"), tmp_path / "rec_DMD1.meta")
    return str(tmp_path / "rec_DMD1-CYCLE-000000.dat")


def test_multidatafiles_parses_the_shared_metadata_once(tmp_path, monkeypatch):
    first = _split_recording(tmp_path)
    parsed = []
    real = datafile_module.MetaData

    def counting(name):
        parsed.append(name)
        return real(name)

    monkeypatch.setattr(datafile_module, "MetaData", counting)
    multi = MultiDataFiles(first)
    assert len(multi.hDataFiles) == 3
    assert parsed == [str(tmp_path / "rec_DMD1.meta")]
    assert all(df.metaData is multi.metaData for df in multi.hDataFiles)

    # a DataFile opened on its own parses its own metadata, as before
    alone = DataFile(first)
    assert len(parsed) == 2
    assert alone.metaData is not multi.metaData

    # and every file of the group is what it is when opened alone
    for df in multi.hDataFiles:
        assert df.numCycles == alone.numCycles
        assert df.header == alone.header
        np.testing.assert_array_equal(df.lineHeaderIdxs, alone.lineHeaderIdxs)
        np.testing.assert_array_equal(df.lineDataStartIdxs, alone.lineDataStartIdxs)
        np.testing.assert_array_equal(df.lineFastZIdxs, alone.lineFastZIdxs)
        assert len(df.lineSuperPixelIDs) == len(alone.lineSuperPixelIDs)
        for a, b in zip(df.lineSuperPixelIDs, alone.lineSuperPixelIDs):
            np.testing.assert_array_equal(a, b)
        assert df.metaData.linePeriod_s == alone.metaData.linePeriod_s


def test_datafile_cache_is_optional_and_filled(tmp_path):
    first = _split_recording(tmp_path, n_files=1)
    cache = {}
    a = DataFile(first, metaDataCache=cache)
    b = DataFile(first, metaDataCache=cache)
    assert list(cache) == [a.metaDataFileName]
    assert a.metaData is b.metaData is cache[a.metaDataFileName]
