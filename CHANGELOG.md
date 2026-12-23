# Changelog

## 2026.12.24

### Wrong results

- **2026.11.03 and earlier: files without 3D coordinates were loaded as a 3D structure.** A SMILES or InChI file put all atoms on one point, and a 2D drawing (CDX, CDXML, MRV) was loaded flat and without its implied hydrogens, benzene as C6. A 3D structure with hydrogens is now generated for such files, and the status bar says so. It is not optimized. Input files made from such an import should be compared by their atom count and made again. Structures that are flat but have all their hydrogens stay as they are.

### Fixes

- Importing over unsaved work asks first, as the host does. The old drawing and constraints are removed instead of staying under the new molecule, and the undo history starts again.
- Coordinates keep all their decimals in both directions; they were rounded to four.
- The status bar says when hydrogens are missing in a file with 3D coordinates.

## 2026.11.03

- Discover supported formats without a progress dialog during startup or plugin reload.
- Keep conversion progress, cancellation and worker timeouts.

## 2026.11.02

- Move the collection's OpenBabel Conversion Tool into its own packaged plugin.
- Keep import/export, molecule selection, cancellation, bounds and format caching.
- Extract the native format-discovery and conversion scripts into standalone files.
- Offer first-party runtime code under GPL-2.0-or-later; preserve third-party terms.
- Include the source, GPLv2 text and documented process boundary in the release ZIP.
- Migrate collection regression tests and add distribution/boundary checks.
