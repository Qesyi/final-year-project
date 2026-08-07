"""
merge_datasets.py
Merges the current food ingredients dataset with the NutriLens dataset.
Then trains yolov8m on the combined dataset for 100 epochs.
"""

from roboflow import Roboflow
from ultralytics import YOLO
import os
import shutil
import glob
import yaml

if __name__ == '__main__':

    # ── Step 1: Download NutriLens dataset ───────────────────
    print("Downloading NutriLens dataset...")
    rf = Roboflow(api_key=os.environ['ROBOFLOW_API_KEY'])
    project = rf.workspace("nutrilens-qvsz6").project("food-ingredients-detection-nxe34")
    version = project.version(1)
    nutrilens = version.download("yolov8")
    nutrilens_path = nutrilens.location
    print(f"NutriLens dataset downloaded to: {nutrilens_path}")

    # ── Step 2: Load both data.yaml files ────────────────────
    current_path = "FOOD-INGREDIENTS-detection-1"
    current_yaml_path = f"{current_path}/data.yaml"
    nutrilens_yaml_path = f"{nutrilens_path}/data.yaml"

    with open(current_yaml_path, 'r') as f:
        current_yaml = yaml.safe_load(f)
    with open(nutrilens_yaml_path, 'r') as f:
        nutrilens_yaml = yaml.safe_load(f)

    print("\nCurrent dataset classes:", current_yaml['names'])
    print("\nNutriLens dataset classes:", nutrilens_yaml['names'])

    # ── Step 3: Merge class lists ─────────────────────────────
    current_classes = [c.strip() for c in current_yaml['names']]
    nutrilens_classes = [c.strip() for c in nutrilens_yaml['names']]

    merged_classes = list(current_classes)
    nutrilens_class_mapping = {}

    print("\nMapping NutriLens classes to merged classes:")
    for i, cls in enumerate(nutrilens_classes):
        existing_idx = None
        for j, existing in enumerate(merged_classes):
            if cls.lower() == existing.lower():
                existing_idx = j
                break
        if existing_idx is not None:
            nutrilens_class_mapping[i] = existing_idx
            print(f"  '{cls}' → existing class {existing_idx} '{merged_classes[existing_idx]}'")
        else:
            nutrilens_class_mapping[i] = len(merged_classes)
            print(f"  '{cls}' → NEW class {len(merged_classes)}")
            merged_classes.append(cls)

    print(f"\nTotal merged classes: {len(merged_classes)}")

    # ── Step 4: Create merged dataset folder ─────────────────
    merged_path = "FOOD-MERGED-dataset"
    for split in ['train', 'valid', 'test']:
        os.makedirs(f"{merged_path}/{split}/images", exist_ok=True)
        os.makedirs(f"{merged_path}/{split}/labels", exist_ok=True)

    # ── Step 5: Copy current dataset files ───────────────────
    print("\nCopying current dataset files...")
    for split in ['train', 'valid', 'test']:
        src_img = f"{current_path}/{split}/images"
        src_lbl = f"{current_path}/{split}/labels"
        if os.path.exists(src_img):
            for f in glob.glob(f"{src_img}/*"):
                shutil.copy(f, f"{merged_path}/{split}/images/")
            for f in glob.glob(f"{src_lbl}/*"):
                shutil.copy(f, f"{merged_path}/{split}/labels/")
    print("Current dataset copied!")

    # ── Step 6: Copy NutriLens files with remapped labels ────
    print("\nCopying and remapping NutriLens labels...")
    for split in ['train', 'valid', 'test']:
        src_img = f"{nutrilens_path}/{split}/images"
        src_lbl = f"{nutrilens_path}/{split}/labels"

        # Handle 'val' vs 'valid'
        if not os.path.exists(src_img) and split == 'valid':
            src_img = f"{nutrilens_path}/val/images"
            src_lbl = f"{nutrilens_path}/val/labels"

        if not os.path.exists(src_img):
            print(f"  Skipping {split} — folder not found")
            continue

        img_files = glob.glob(f"{src_img}/*")
        print(f"  Copying {len(img_files)} {split} images...")
        for img_path in img_files:
            filename = os.path.basename(img_path)
            name_no_ext = os.path.splitext(filename)[0]

            # Add prefix to avoid filename conflicts
            new_img_name = f"nutrilens_{filename}"
            shutil.copy(img_path, f"{merged_path}/{split}/images/{new_img_name}")

            # Remap label file
            label_path = f"{src_lbl}/{name_no_ext}.txt"
            new_label_name = f"nutrilens_{name_no_ext}.txt"
            if os.path.exists(label_path):
                with open(label_path, 'r') as lf:
                    lines = lf.readlines()
                new_lines = []
                for line in lines:
                    parts = line.strip().split()
                    if parts:
                        old_cls = int(parts[0])
                        new_cls = nutrilens_class_mapping.get(old_cls, old_cls)
                        new_lines.append(f"{new_cls} {' '.join(parts[1:])}\n")
                with open(f"{merged_path}/{split}/labels/{new_label_name}", 'w') as lf:
                    lf.writelines(new_lines)

    print("NutriLens dataset copied and remapped!")

    # ── Step 7: Write merged data.yaml ───────────────────────
    merged_yaml = {
        'train': f'{os.path.abspath(merged_path)}/train/images',
        'val': f'{os.path.abspath(merged_path)}/valid/images',
        'test': f'{os.path.abspath(merged_path)}/test/images',
        'nc': len(merged_classes),
        'names': merged_classes
    }

    with open(f"{merged_path}/data.yaml", 'w') as f:
        yaml.dump(merged_yaml, f, allow_unicode=True)

    print(f"\nMerged data.yaml written!")
    print(f"Total classes: {len(merged_classes)}")

    train_count = len(glob.glob(f"{merged_path}/train/images/*"))
    valid_count = len(glob.glob(f"{merged_path}/valid/images/*"))
    print(f"Train images: {train_count}")
    print(f"Valid images: {valid_count}")

    # ── Step 8: Train on merged dataset ──────────────────────
    print("\nStarting training on merged dataset...")
    model = YOLO('yolov8m.pt')
    results = model.train(
        data=f'{os.path.abspath(merged_path)}/data.yaml',
        epochs=100,
        imgsz=640,
        batch=8,
        name='food_ingredients_v4',
        exist_ok=True,
        workers=4,
        patience=15,
        device=0
    )

    print("\nTraining complete!")
    print("Model saved to: runs/detect/food_ingredients_v4/weights/best.pt")
    print("\nTo use the new model run:")
    print("  copy runs\\detect\\food_ingredients_v4\\weights\\best.pt food_best.pt")