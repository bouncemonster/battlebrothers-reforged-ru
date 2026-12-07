# Source notices for private VP4.1 candidates

Proper Druid 0.5.2 and Proper Necromancer 0.5.2 were built from the author's GitHub repository: https://github.com/Suor/battle-brothers-mods.git.

- Druid tag `druid-0.5.2`, commit `3b19f145c721e21de33740586cc2eeb8d13ed368`; full notice: `notices/druid-0.5.2-LICENSE.txt`.
- Necromancer tag `necro-0.5.2`, commit `b1e3905b20d0376315d86cedc14fa73c5bbf3432`; full notice: `notices/necro-0.5.2-LICENSE.txt`.

Both pinned repository LICENSE files carry the BSD-2-Clause terms and the copyright of Alexander Schepanovski, a.k.a. hackflow, a.k.a. Suor, 2020–2025. The complete original notices accompany these candidate archives. The author Makefiles do not put LICENSE inside the gameplay ZIP, so the accompanying notice files must travel with the archives.

Every gameplay ZIP payload byte, including images and Russian dictionaries, remains identical to the selected author's Git objects. Only ZIP metadata, ordering and compression have been normalized. This source selection documents the GitHub revisions; it does not assert that separately distributed Nexus packages or third-party assets have been independently relicensed or cleared for publication.

The local checking toolchain is separate from the gameplay archives: Squirrel 3.0.7 stable from the official SourceForge distribution, Rosetta CLI 0.5.0 and Battle Brothers stdlib 2.6. Source URLs, source hashes and commits are recorded in `source/provenance.json`; their original notices remain in their corresponding toolchain source trees. These tools are not bundled inside either mod ZIP.
