# SmartWall – Gesture Controlled Interactive Dashboard

SmartWall is a Python-based interactive dashboard that uses computer vision and hand gestures to create a touch-free user experience.

It allows users to interact with different applications using hand movements captured through a webcam.

## Features

- **Air Drawing:** Draw on a digital canvas using hand gestures.
- **Gesture Control:** Navigate and interact with the dashboard using hand movements.
- **Quick Notes:** Create, edit, save and delete notes.
- **Drawing Tools:** Choose brush colours and sizes.
- **Eraser:** Erase unwanted parts of drawings using gestures.
- **Undo and Redo:** Easily manage drawing changes.
- **Save Drawings:** Save your artwork as PNG images.
- **Settings:** Adjust camera, gesture cursor, brightness and gesture sensitivity.

## Technologies Used

- Python
- OpenCV
- MediaPipe
- Pygame
- NumPy
- JSON

## Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/nitimehta20/SmartWall.git
   ```

2. Navigate to the project folder:

   ```bash
   cd SmartWall
   ```

3. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

4. Activate the virtual environment (Windows):

   ```powershell
   .\venv\Scripts\activate
   ```

5. Install the required libraries:

   ```bash
   pip install pygame opencv-python mediapipe==0.10.21 numpy
   ```

## Run the Project

Start the application using:

```bash
python main.py
```

Make sure your webcam is connected and enabled.

## Project Structure

```text
SmartWall/
│
├── modules/
│   └── gestures.py
│
├── assets/
│   ├── icons/
│   └── sounds/
│
├── main.py
├── hand_tracking.py
├── air_drawing.py
└── .gitignore
```

## Future Improvements

- Add more gesture-based applications.
- Improve hand gesture recognition.
- Add additional interactive dashboard features.

## Author

Developed as a personal Python and Computer Vision project.

**GitHub:** https://github.com/nitimehta20
