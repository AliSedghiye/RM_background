from rembg import remove
from PIL import Image
import os

def remove_background(input_path, output_path):
    input_image = Image.open(input_path)
    output_image = remove(input_image)
    output_image.save(output_path)

def process_image(uploaded_file):
    input_path = os.path.join('static', 'uploads', uploaded_file.filename)
    output_path = os.path.join('static', 'uploads', 'output_' + uploaded_file.filename)

    uploaded_file.save(input_path)
    remove_background(input_path, output_path)

    return output_path