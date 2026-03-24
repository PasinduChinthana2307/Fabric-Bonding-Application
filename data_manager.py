import json
import os
import shutil

FILE_NAME = "parts_data.json"

def load_data():
    if not os.path.exists(FILE_NAME):
        return {}
    with open(FILE_NAME, "r") as f:
        return json.load(f)

def save_data(data):
    with open(FILE_NAME, "w") as f:
        json.dump(data, f, indent=4)

def add_part(part_number, points, bed_color):
    data = load_data()
    data[part_number] = {
        "points": points,
        "bed_color": bed_color
    }
    save_data(data)

def get_part(part_number):
    data = load_data()
    return data.get(part_number, None)


    
def delete_part(part_number):
    data = load_data()

    if part_number in data:
        # 1️⃣ Remove from JSON
        del data[part_number]
        save_data(data)

        # 2️⃣ Remove folder
        part_path = os.path.join("data", part_number)

        if os.path.exists(part_path):
            shutil.rmtree(part_path)
            print("Folder deleted:", part_path)
        else:
            print("Folder not found:", part_path)

        return True
    else:
        return False    