import sys
import io
import argparse
import os
from google import genai
from google.genai import types as genai_types
from PIL import Image

def evaluate_neuron(neuron_id, image_dir=".", api_key=None):
    """Sends 3 views of a neuron to Gemini and asks for evaluation."""
    
    if api_key is None:
        api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        return False
        
    try:
        gemini_client = genai.Client(api_key=api_key)
    except Exception as e:
        print(f"Error initializing Gemini client: {e}", file=sys.stderr)
        return False

    images = []
    for i in range(1, 4):
        img_path = os.path.join(image_dir, f"neuron_{neuron_id}_view{i}.png")
        if not os.path.exists(img_path):
            print(f"Error: Missing image {img_path}. Did you run capture_mesh.py first?", file=sys.stderr)
            return False
            
        try:
            img = Image.open(img_path)
            images.append(img)
        except Exception as e:
            print(f"Error opening image {img_path}: {e}", file=sys.stderr)
            return False

    print(f"\nSending 3 views of neuron {neuron_id} to Gemini Vision...")
    
    prompt = """
    These are 3 views (side, front, isometric) of a 3D neuron mesh from an electron microscopy connectome.
    
    A 'cell body' or 'soma' is a large, rounded, bulbous blob where the nucleus lives.
    It is much larger and rounder than the thin axon/dendrite branches extending from it.
    Glia are support cells that look like flat sheets, clouds, blobs, or sponges, without clear tree-like branching.
    Complete neurons usually have a highly branched tree-like structure, while false splits might look like abruptly cut-off stumps.

    Please evaluate the neuron based on the following questions:
    1. Does this neuron appear to have a cell body (soma)? If yes, where is it (left/right/top/bottom, which view)?
    2. Does this look like a complete neuron (tree-like with extensive branching) or a fragment/stump?
    3. Could this be a glia cell instead of a neuron (does it look like a sheet/cloud/sponge)?
    4. What is your overall confidence in this assessment: LOW / MEDIUM / HIGH?

    Format your response clearly with these 4 points. Provide short reasoning (1-2 sentences) for each point.
    """

    # Build content parts: prompt text + 3 images
    contents = [prompt]
    for img in images:
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        contents.append(genai_types.Part.from_bytes(data=buf.getvalue(), mime_type='image/png'))

    try:
        response = gemini_client.models.generate_content(
            model='gemini-2.0-flash',
            contents=contents
        )
        print("\n======= AI Evaluation Result =======")
        print(response.text)
        print("====================================")
        return True
    except Exception as e:
        print(f"Error during Gemini API call: {e}", file=sys.stderr)
        return False

def main():
    parser = argparse.ArgumentParser(description="Evaluate 3D mesh screenshots of a neuron using Gemini Vision.")
    parser.add_argument("neuron_id", type=int, help="The ID of the neuron to process")
    parser.add_argument("--imgdir", type=str, default=".", help="Directory containing the view PNGs")
    args = parser.parse_args()

    success = evaluate_neuron(args.neuron_id, args.imgdir)
    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
