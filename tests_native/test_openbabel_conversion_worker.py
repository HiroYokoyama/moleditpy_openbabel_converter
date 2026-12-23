"""Use the real engine while forbidding its import in the GUI process."""

import os
import subprocess
import sys
from pathlib import Path


def test_real_openbabel_import_and_export_are_isolated(tmp_path):
    plugin = (
        Path(__file__).resolve().parents[1]
        / "openbabel_converter/__init__.py"
    )
    script = r'''
import importlib.abc
import importlib.util
import json
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from rdkit import Chem
from rdkit.Chem import AllChem

class ForbidEngineImport(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "openbabel" or fullname.startswith("openbabel.") or fullname == "pybel":
            raise AssertionError("The GUI process must not import native Open Babel")

sys.meta_path.insert(0, ForbidEngineImport())
app = QApplication([])
spec = importlib.util.spec_from_file_location("conversion_tool", sys.argv[1])
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
assert plugin.OBABEL_AVAILABLE is None
assert plugin._ensure_formats(), "Real engine format discovery failed"
assert "smi" in plugin.pybel.informats
directory = Path(sys.argv[2])
source = directory / "benzene.smi"
source.write_text("c1ccccc1 benzene\n", encoding="utf-8")
records = plugin._read_molecules(str(source), "smi", None)
assert len(records) == 1 and records[0].formula == "C6H6"
block = records[0].write("mol")
assert Chem.MolFromMolBlock(block).GetNumAtoms() == 6
molfile = directory / "benzene.json"
molfile.write_text(json.dumps({"block": block, "coords": None}), encoding="utf-8")
output = directory / "export.smi"
plugin._run_conversion(plugin._CONVERSION_SCRIPT, ["export", "smi", str(molfile), str(output)], None)
assert Chem.MolFromSmiles(output.read_text().split()[0]).GetNumAtoms() == 6

# Decimals survive in both directions.
exact = [[0.0, 0.0, 0.123456789], [0.0, 0.0, 1.234567891]]
nitrogen = Chem.MolFromSmiles("N#N")
nitrogen.AddConformer(Chem.Conformer(2))
source = directory / "n2.xyz"
source.write_text("2\n\n" + "\n".join("N %.9f %.9f %.9f" % tuple(p) for p in exact))
(record,) = plugin._read_molecules(str(source), "xyz", None)
rd_mol, note, _ = plugin._build_molecule(record, record.write("mol"))
assert not note
assert abs(rd_mol.GetConformer().GetPositions() - exact).max() < 1e-9
molfile.write_text(json.dumps({"block": Chem.MolToMolBlock(nitrogen), "coords": exact}))
output = directory / "n2_out.xyz"
plugin._run_conversion(plugin._CONVERSION_SCRIPT, ["export", "xyz", str(molfile), str(output)], None)
assert "1.23457" in output.read_text()

# A line notation gets a 3D structure with hydrogens and keeps its stereo.
source = directory / "chiral.smi"
source.write_text("C[C@H](F)/C=C/Cl\n", encoding="utf-8")
(record,) = plugin._read_molecules(str(source), "smi", None)
rd_mol, note, generated = plugin._build_molecule(record, record.write("mol"))
assert generated and "no coordinates" in note
assert rd_mol.GetNumAtoms() == 12 and rd_mol.GetConformer().Is3D()
Chem.AssignStereochemistryFrom3D(rd_mol)
assert Chem.MolToSmiles(Chem.RemoveHs(rd_mol)) == Chem.CanonSmiles("C[C@H](F)/C=C/Cl")

# So does a 2D drawing without its hydrogens; a planar structure with all of them stays.
drawing = Chem.MolFromSmiles("C[C@H](F)c1ccccc1")
AllChem.Compute2DCoords(drawing)
source = directory / "drawing.sdf"
source.write_text(Chem.MolToMolBlock(drawing) + "$$$$\n")
(record,) = plugin._read_molecules(str(source), "sdf", None)
rd_mol, note, generated = plugin._build_molecule(record, record.write("mol"))
assert generated and "2D drawing" in note and rd_mol.GetNumAtoms() == 18
Chem.AssignStereochemistryFrom3D(rd_mol)
assert Chem.MolToSmiles(Chem.RemoveHs(rd_mol)) == Chem.CanonSmiles("C[C@H](F)c1ccccc1")
source = directory / "ethene.sdf"
flat = Chem.AddHs(Chem.MolFromSmiles("C=C"))
AllChem.Compute2DCoords(flat)
source.write_text(Chem.MolToMolBlock(flat) + "$$$$\n")
(record,) = plugin._read_molecules(str(source), "sdf", None)
rd_mol, note, generated = plugin._build_molecule(record, record.write("mol"))
assert not generated and "flat" in note
assert abs(rd_mol.GetConformer().GetPositions() - record.coords).max() == 0
assert not any(name == "openbabel" or name.startswith("openbabel.") for name in sys.modules)
'''
    environment = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_API="pyside6")
    result = subprocess.run(
        [sys.executable, "-c", script, str(plugin), str(tmp_path)],
        env=environment,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
