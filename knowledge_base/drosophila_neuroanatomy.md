# Drosophila Neuroanatomy constraints for Proofreading

To effectively spot errors, the proofreading logic relies on absolute biological invariants found in the *Drosophila* central nervous system. The most important of these invariants involves the Cell Body (Soma).

## The Principle of Unipolarity

Unlike typical mammalian neurons (which are often multipolar, with many dendrites extending directly from the cell body in all directions), **nearly all neurons in the insect brain are unipolar**.

### Structural Implications
1. The cell body (soma) is located in the outer rind (cortex) of the brain.
2. **A single, prominent stalk**—the primary neurite—extends from the soma inward toward the dense synaptic regions (neuropil).
3. All complex branching (both dendritic input trees and axonal output terminals) occurs *after* this primary neurite enters the neuropil.

**Proofreading Rule:** If a singular cell body structure has multiple major, thick branches emerging immediately and independently from it (making it look like a starfish or a mammalian motor neuron), it is almost certainly a **False Merge**. Two or more separate unipolar neurons have been accidentally glued together at their cell bodies.

## Identifying the Soma (Cell Body)

The soma is the easiest architectural anchor point to find in the EM data.

- **In 2D Cross-sections:** It appears as a massive, sweeping clear oval or circular area, vastly larger than the cross-sections of typical neurites (which look like tiny dots or thin tubes). It spans many Z-slices.
- **In 3D Meshes:** It stands out as a solid, massive, bulbous "blob" acting as an anchor point at the far end of the neuron's primary stalk. It lacks the complex, spiny, or thin branching seen in the rest of the cell.

**Proofreading Rule:** A fully reconstructed, "complete" neuron *must* include exactly one cell body. If an arbor lacks a cell body, it is a **False Split**. If a single mesh containing multiple distinct arbors has more than one cell body, it is a massive **False Merge**.

## Distinguishing Neurons from Glia

Glia (glial cells) are **not** neurons. They are support cells with fundamentally different morphology. When selecting segments in Neuroglancer, it is critical to distinguish between the two.

### Neuron Characteristics (in 3D mesh)
- **Tree-like branching**: Clear, distinct branches that fork and taper — like a tree or bush
- **Directional structure**: Has polarity — a soma on one end, with a primary neurite leading to branching arbors
- **Thin, elongated processes**: Axons and dendrites are thin, wire-like extensions
- **Soma visible**: A solid, bulbous blob at one end (the cell body), with a single stalk extending from it
- **Branches occupy specific neuropil regions**: Arbors target defined brain regions

### Glia Characteristics (in 3D mesh)
- **Sheet-like / membrane-like**: Flat, spread-out surfaces rather than thin branches
- **Blob-like / cloud-like**: Dense, amorphous masses without clear branching patterns
- **Wrapping morphology**: Looks like they are wrapping around or filling spaces between other structures
- **No polarity or directionality**: Processes extend in all directions without a clear trunk
- **No distinct soma-to-arbor structure**: No clear single stalk → branching pattern
- **Sponge-like or foamy texture**: May appear porous or have irregular surfaces

### Quick Decision Rule
> After a segment's 3D mesh loads, ask: **"Does this look like a tree/bush (branching, directional, with thin wire-like processes) or a cloud/sheet/sponge (amorphous, wrapping, no clear branching direction)?"**
> - **Tree/bush** → Likely a **neuron** ✅
> - **Cloud/sheet/sponge** → Likely **glia** ❌ → Deselect and try another segment

### Quantitative Heuristics (Mesh Chunks)
While morphology is the ultimate ground truth, the number of mesh chunks (visible in the Segment Info panel when inspecting a segment) can provide a hint:
- **< 20 chunks**: Frequently (though not always) lone fragments or very small, incomplete reconstructions.
- **50 - 150 chunks**: Typical for many interneurons and projection neurons.
- **> 300 chunks**: Very large, complex projection neurons OR massive glia networks. If a segment has 300+ chunks but forms a dense, localized blob rather than a wide-reaching arbor, it is almost certainly a glial cell.
