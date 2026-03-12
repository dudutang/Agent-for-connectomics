# Neuroglancer Navigation & UI Control

To effectively explore and proofread neurons, one must master both 2D (cross-sectional) and 3D (mesh) navigation within Neuroglancer.

## Core Navigation Principles

### 2D View (Cross-sections)
- **Panning:** Click and drag the mouse in any 2D panel to pan across the slice.
- **Z-Stepping (Scrolling):** Use the mouse wheel (WITHOUT holding Control) to scroll through standard Z-slices.
- **Zooming 2D:** Hold `Control` + mouse wheel to zoom in/out within the 2D cross-section.
- **Selection:** **Double-click** on a specific region/blob in the 2D view to select that segment and highlight it. Its corresponding 3D mesh will begin loading.

### 3D View (Mesh Reconstruction)
- **Rotation:** LEFT-CLICK and drag within the 3D panel to rotate the rendered mesh.
- **Zooming:** Hold `Control` + Mouse Wheel to zoom in and out of the 3D structure.
- **Panning:** RIGHT-CLICK and drag to pan/translate the view.
- **Centering:** Double-clicking within the 3D view centers the camera on the cursor location.
- **Maximizing View:** Click the small square icon in the upper right of the 3D panel to maximize it for full structural inspection.

## Critical UI Rules

### NEVER Touch the Layer Tabs
The tabs at the top left of the screen (`Maryland (USA)-image`, `Public Release 783-segmentation_with_graph`) act as toggles. Clicking them turns the layer OFF, causing the EM images to disappear (gray screen). If the images are already loaded and visible, **do not click these tabs**.

### NEVER Use Keyboard Arrow Keys
Arrow keys (↑ ↓ ← →) change the 2D Z-plane position. This shifts the cross-section view to a completely different slice and loses the current position. Always use mouse interactions for navigation.

### Always Hover Over the Target Panel First
Before scrolling to zoom or change Z-slices, you **must explicitly move the mouse cursor to hover over the specific panel** you want to affect. If you want to zoom the 3D mesh, the mouse must be over the 3D panel. If you want to zoom the 2D EM image, the mouse must be over the 2D panel.

### Always Hold Control When Zooming
Plain mouse wheel scroll (without Control) changes the Z-slice in 2D views. To actually zoom in/out in both 2D and 3D views, you must hold `Control` while scrolling.

## Segment Selection & Verification

### Verifying a Selection
After double-clicking to select a neuron in the 2D view:
1. Look at the right-side `LAYER CONTROLS` panel → `Rendering` tab → `Segment Selection` section.
2. A segment ID number should appear in the list under `Hide segment ID 0`.
3. If NO number appears, the selection missed. Try double-clicking a different profile.

### Identifying Lone Fragments
After selecting a segment, wait ~15 seconds for the 3D mesh to load. If the mesh is just a tiny dot, line, or small broken shape, it is a **lone fragment** — an invalid, incomplete reconstruction. Clear it and select a different soma.

### Deselection
- Click the small "x" next to the segment ID in the Segment Selection panel to clear it.
- Click the "remove all segment IDs" trash icon to clear all selections.

## Full Neuron Framing (Adaptive Zoom Loop)
To ensure the entire neuron structure is visible and centered in a screenshot, **never use a fixed number of zooms**. Use the adaptive loop:
1. **Adaptive Zoom OUT**: Hold `Control` + scroll down a few times. Visually check all 4 edges of the screen. If any part of the 3D mesh touches or extends beyond an edge, zoom out more. Repeat until the entire structure is fully contained within the viewport with black margins on all sides.
2. **Pan to center**: RIGHT-CLICK and drag to move the neuron to the exact center of the screen.
3. **Zoom IN carefully**: Hold `Control` + scroll up until the neuron fills 60-70% of the screen with comfortable margins. If it touches the edge again, zoom back out.

> **After every 3D rotation**, you MUST repeat this full adaptive sequence. Rotating often throws the structure off-center or partially out of view in the Z-depth, causing parts to be cut off.

## Troubleshooting

### Gray Screen / No EM Images
If the 2D panels show a gray screen instead of colorful cross-sections:
- The layer tabs may have been accidentally toggled off.
- Fix: Left-click the deactivated tab to re-enable it, OR open a new sandbox window.

### Mesh Not Loading
- Large or complex neurons can take significant time to render in 3D.
- If the 3D view remains black after selection, toggle the `Load layer meshes` checkbox off and back on in the Layer Controls panel to force a refresh.

## Actionable Automation Steps
When scripting a browser subagent:
1. Ensure the workspace is clean (0 segments selected) before starting a new search.
2. Rely on the 2D cross-sections to find distinct, large circular profiles (somata) and select them via double-click.
3. Explicitly wait (15 seconds) after a selection before evaluating or capturing the 3D mesh.
4. Always verify the segment ID appeared in the Segment Selection panel.
5. Always use `Control` + scroll for zooming. Never use plain scroll or arrow keys.
6. Never click the layer tabs at the top of the screen.
