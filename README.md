# UniVerse LMS — Online University Course Management System

A web-based Learning Management System (LMS) built with **Python (Flask)** and **SQLite3** for **CSE232: Advanced Software Engineering** (Supervised by Prof. Dr. Farouk Ibrahim & Eng. Mariam Emad).

## Team Members (Computer Science Dept - 03)
* **Yousef Mohamed Ahmed** (`2023030073`)
* **Amr Adel Abdeen** (`2023030071`)
* **Mohamed Ibrahim Mohamed** (`2023030083`)
* **Norhan Emad Mohamed** (`2023030068`)

## Key Features
* **Role-Based Access Control (RBAC):** Dedicated dashboards for Admin, Instructor/TA, and Student.
* **Protected View-Only Reader:** Secure online PDF viewer (`#toolbar=0`, right-click disabled) preventing unauthorized downloads of course materials and assignment sheets.
* **Assignment & Grading Lifecycle:** Instructors publish assignments with optional sheets; students upload solutions; instructors grade (0–100) with instant feedback.
* **Automated ID & Department Routing:** Auto-generates institutional emails and extracts department codes (`01` Business, `02` Engineering, `03` CS).

## Installation & Running Locally
1. Install dependencies:
   ```bash
   pip install -r requirements.txt