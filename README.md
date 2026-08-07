# есть что есть

The name is a Russian pun that doesn't survive translation cleanly, but the short version: "есть" means both "to eat" and "there is/there exists," so "есть что есть" reads two ways at once — "there's something to eat" and "eat what there is." Which is basically the app's whole pitch: point a camera at whatever's sitting in your fridge, and it tells you what you can cook with it.

## Demo

*(short screen recording coming soon — showing the upload → detection → recipes flow end to end)*

## What it actually does

You upload a photo (or use your webcam) of your ingredients, and a YOLOv8 model I fine-tuned myself picks out what's in the frame — tomatoes, capsicum, whatever. Those detections show up as editable tags, so if the model misses something or gets it wrong, you can remove a tag or type in what it missed before searching. From there it hits the Spoonacular API and pulls back real recipes you can actually make, each with a full ingredients list and step-by-step instructions. AI recognition requires an account — every search gets saved to your profile automatically, so you can look back at what you've cooked.

Here's roughly what a run looks like: you drop in a photo of two tomatoes, it comes back with "Tomato" and "Capsicum" as detected tags (each removable, plus a box to add more by hand), and below that a grid of recipe cards — Caprese salad, penne arrabiata, roasted sea bream — each with its own photo and a "View Recipe" button that opens the full recipe in a modal.

## The model

This is the part I actually spent most of my time on. I started from a 120-class food ingredient dataset on Roboflow (~24k source images, CC BY 4.0), then wrote a script to merge in a second dataset — NutriLens — matching up overlapping classes by name and remapping the rest, which roughly doubled the training set to about 44k training images across the same 120 classes. I fine-tuned YOLOv8m on the merged set for 100 epochs (with early-stopping patience so it wouldn't overtrain), which took about a day and a half running locally on my GPU.

Final numbers on the validation set: **91.4% mAP50**, **85.5% mAP50-95**, **95.5% precision**, **88.3% recall**. Training curves and a confusion matrix are in `runs/detect/food_ingredients_v4/` if you want to see how it got there — precision climbs fast in the first ~10 epochs and the model spends the rest of the run mostly tightening up recall and localization.

Worth being honest about: this is validated on the dataset's own held-out split, not on messy real-world kitchen photos with bad lighting or weird angles, so real-world accuracy on any given photo will vary — that's part of why the ingredient tags are editable instead of locked.

## How it's built

- **Backend:** Flask, with Flask-SQLAlchemy for the database (SQLite locally, Postgres in production) and Flask-Limiter for rate limiting so the public demo can't get hammered or accidentally burn through the recipe API's daily quota.
- **Detection:** Ultralytics YOLOv8, fine-tuned as described above.
- **Recipes:** the Spoonacular API, queried live with whatever ingredients are currently in the tag list.
- **Auth:** session-based, passwords hashed with Werkzeug's PBKDF2 implementation — nothing homemade.
- **Frontend:** plain HTML/CSS/JS, no framework. Drag-and-drop upload, webcam capture, an EN/RU language toggle, the works.

## Running it locally

```
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Fill in `.env` with your own `SECRET_KEY` and `SPOONACULAR_API_KEY` (get one free at [spoonacular.com/food-api](https://spoonacular.com/food-api)), then:

```
py app.py
```

and open `http://127.0.0.1:5000`.

## What I'd build next

A few things I know are rough edges rather than finished: profile pictures are stored on local disk, so they don't survive a redeploy on most free hosting — moving them to object storage is the obvious fix. There's no email verification or password reset flow yet. And I'd like to eventually show a confidence score next to each detected ingredient instead of just a flat list, so it's clearer when the model is unsure.

## Credits

- Ingredient detection dataset: [Food Ingredients Detection](https://universe.roboflow.com/food-detection-d7q6o/food-ingredients-detection-6ce7j/dataset/1) and NutriLens, both via Roboflow, CC BY 4.0.
- Recipe data: [Spoonacular API](https://spoonacular.com/food-api).
