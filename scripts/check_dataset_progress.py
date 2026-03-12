
import os
import glob

import time
import argparse

def check_progress():
    base = 'data'
    categories = ['glia', 'complete', 'fragment']
    
    total_json = 0
    total_png = 0
    
    print('=== VLM DATASET EXTRACTION STATUS ===\n')
    
    if not os.path.exists(base):
        print("Data directory not yet created.")
        return

    for cat in categories:
        cat_dir = os.path.join(base, cat)
        if os.path.exists(cat_dir):
            jsons = len(glob.glob(os.path.join(cat_dir, '*.json')))
            pngs = len(glob.glob(os.path.join(cat_dir, '*.png')))
            total_json += jsons
            total_png += pngs
            
            # Progress bar calculation
            target = 30
            filled = int(20 * jsons / target)
            bar = '█' * filled + '-' * (20 - filled)
            
            print(f'{cat.upper():<10} | [{bar}] {jsons:2d}/{target} neurons | {pngs:3d} images')
        else:
            print(f'{cat.upper():<10} | Directory not found yet')
            
    print('\n-------------------------------------')
    print(f'Total progress: {total_json} / 90 neurons ({total_json/90:.1%})')
    print('Note: Stale IDs are resolved to live IDs automatically.')

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Live refresh every 5s")
    args = parser.parse_args()
    
    if args.live:
        try:
            while True:
                os.system('clear')
                print(f"Refreshed at: {time.strftime('%H:%M:%S')}")
                check_progress()
                time.sleep(5)
        except KeyboardInterrupt:
            print("\nExiting live view.")
    else:
        check_progress()
