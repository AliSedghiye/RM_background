# Flask Background Removal Application

This project is a Flask web application that allows users to upload images and remove their backgrounds using the `rembg` library. 

## Project Structure

```
flask-remove-bg
├── app.py                # Main entry point of the Flask application
├── remove.py             # Logic for removing the background from images
├── requirements.txt      # Project dependencies
├── .gitignore            # Files and directories to ignore in Git
├── README.md             # Documentation for the project
├── templates             # HTML templates for the application
│   ├── index.html        # Main page for uploading images
│   └── result.html       # Page displaying the result after background removal
├── static                # Static files for the application
│   ├── css               # CSS styles
│   │   └── style.css     # Styles for the HTML templates
│   └── uploads           # Directory for temporarily storing uploaded images
└── tests                 # Unit tests for the application
    └── test_app.py       # Tests for ensuring functionality works as expected
```

## Setup Instructions

1. **Clone the repository:**
   ```
   git clone <repository-url>
   cd flask-remove-bg
   ```

2. **Install dependencies:**
   It is recommended to use a virtual environment. You can create one using:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
   Then install the required packages:
   ```
   pip install -r requirements.txt
   ```

3. **Run the application:**
   Start the Flask application by running:
   ```
   python app.py
   ```
   The application will be accessible at `http://127.0.0.1:5000`.

## Usage

- Navigate to the main page of the application.
- Upload an image file (PNG or JPEG).
- The application will process the image and display the result with the background removed.

## Telegram Bot Setup

How to Set Up and Run:

1. Get a Bot Token:
   - Message https://t.me/BotFather on Telegram
   - Send /newbot and follow the instructions
   - Copy the bot token

2. Set Up Environment:
   ```
   cp .env.example .env
   # Edit .env and add your bot token
   ```

3. Install Dependencies:
   ```
   pip install -r requirements.txt
   ```

4. Run the Bot:
   ```
   python run_bot.py
   # or directly: python telegram_bot.py
   ```

Bot Features:

- Photo Processing: Send any image, get background removed
- Document Support: Send images as files for processing
- Commands: /start and /help for user guidance
- Error Handling: Graceful error messages for invalid files
- Clean UI: Processing indicators and emoji feedback

The bot will automatically download images, process them using your existing remove.py functionality, and send back the result with a transparent background as a PNG file.

## License

This project is licensed under the MIT License. See the LICENSE file for details.