# 📚 Study Tracker — Setup Guide

## Requirements
- Python 3 (you already have this ✅)
- macOS (you already have this ✅)

---

## Setup (do this once)

1. **Move this folder** somewhere permanent, like your Desktop or Documents.

2. **Open Terminal** and navigate to the folder:
   ```
   cd ~/Desktop/studytracker
   ```
   (adjust the path if you put it elsewhere)

3. **Install Flask** (one-time):
   ```
   pip3 install flask
   ```

4. **Run the app:**
   ```
   python3 app.py
   ```

5. **Open your browser** and go to:
   ```
   http://localhost:5000
   ```

---

## Every time you want to use it

1. Open Terminal
2. `cd ~/Desktop/studytracker`
3. `python3 app.py`
4. Open `http://localhost:5000`

---

## Your data

All your study sessions are saved in `study.db` in this folder.
To back it up, just copy that file somewhere safe.

---

## Stop the app

Press `Ctrl + C` in Terminal.
