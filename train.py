from roboflow import Roboflow
from ultralytics import YOLO
import yaml
import os

if __name__ == '__main__':
    # Download dataset
    rf = Roboflow(api_key=os.environ['ROBOFLOW_API_KEY'])
    project = rf.workspace("food-detection-d7q6o").project("food-ingredients-detection-6ce7j")
    version = project.version(1)
    dataset = version.download("yolov8")

    # Fix data.yaml with absolute paths
    dataset_path = dataset.location

    with open(f'{dataset_path}/data.yaml', 'r') as f:
        data = yaml.safe_load(f)

    data['train'] = f'{dataset_path}/train/images'
    data['val'] = f'{dataset_path}/valid/images'
    data['test'] = f'{dataset_path}/test/images'

    with open(f'{dataset_path}/data.yaml', 'w') as f:
        yaml.dump(data, f)

    print("data.yaml fixed!")

    # Train
    model = YOLO('yolov8m.pt')
    results = model.train(
        data=f'{dataset_path}/data.yaml',
        epochs=100,
        imgsz=640,
        batch=8,
        name='food_ingredients_v3',
        exist_ok=True,
        workers=4,
        patience=10,
        device=0
    )

    print("Training complete!")
    print("Model saved to: runs/detect/food_ingredients_v2/weights/best.pt")