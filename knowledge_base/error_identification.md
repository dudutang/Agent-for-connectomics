# Error Identification: False Merges vs. False Splits

Identifying errors in EM reconstructions requires understanding what a "healthy", biological neuron should look like versus artificial artifacts created by the segmentation algorithm.

## False Merges

A false merge occurs when the AI algorithm mistakenly connects two distinct neurons together because their membranes were touching or indistinct in the underlying imagery. This is the most common and critical error to fix.

### Visual Hallmarks of a False Merge
1. **Violation of Unipolarity:** If a prominent, thick primary neurite (stalk) branches off in completely opposite directions originating directly from or very near the cell body, it is highly suspect. *Drosophila* neurons typically have a single primary neurite extending from the soma into the neuropil before branching.
2. **"The H-shape" or "The U-shape":** Look for thick, parallel tracts that suddenly connect via a straight, unnatural bridge.
3. **Unexpected Arbor Combinations:** If a neuron has a massive, dense arbor in one brain hemisphere, and a completely separate, massive dense arbor in another, connected by a tenuous single thread, it is likely a merge.
4. **Sudden Thickness Changes:** A very thick branch suddenly terminating onto a very thin, wispy branch at an unnatural angle.

### Correction Strategy
1. Locate the suspicious bridging point or unnatural junction.
2. In the Sandbox, use the **Multicut** tool to draw a line separating the two distinct structures at the exact point of the artificial bridge.

## False Splits

A false split occurs when the AI algorithm fails to connect the entire branching structure of a single neuron, leaving it segmented into multiple, disconnected pieces. 

### Visual Hallmarks of a False Split
1. **Abrupt Terminations:** A thick branch suddenly ending in empty space (a "stump"), rather than tapering off into fine dendritic or axonal twigs.
2. **Missing Somata:** A large, complex arbor floating in the neuropil *without* a connecting primary neurite leading back to a cell body (soma). Every healthy neuron must eventually connect to a cell body.
3. **Orphan Fragments:** Small, disconnected fragments of neurite floating very close to a major stump.

### Correction Strategy
1. Identify the abrupt ending/stump.
2. Find the adjacent "orphan" structure that geometrically aligns with the direction and thickness of the stump.
3. Use the **Merge** tool to fuse the two segments back together.
