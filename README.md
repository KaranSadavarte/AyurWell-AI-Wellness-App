# AyurWell – AI-Assisted Ayurvedic Wellness Web App

## Chapter 1: Introduction

### 1.1 Background
AyurWell combines Ayurvedic wellness guidance with AI-assisted posture monitoring. It helps users understand their wellness patterns and improve posture through a web application.

### 1.2 Problem Statement
Existing solutions provide limited personalization and often focus only on Ayurveda or posture. AyurWell integrates both features into one affordable web platform.

### 1.3 Objectives
- Provide secure user registration and login.
- Predict dominant Dosha using a questionnaire.
- Generate personalized wellness recommendations.
- Monitor posture using a webcam.
- Store user data securely using SQLite.

### 1.4 Need of the Project
Sedentary lifestyles cause posture-related problems. AyurWell provides accessible wellness guidance and posture feedback.

### 1.5 System Overview
The application uses Flask, SQLite, HTML, CSS, JavaScript, MediaPipe Pose, and optional Google Gemini API.

## Chapter 2: Literature Survey

### 2.1 Introduction
The project studies existing Ayurveda applications, posture-monitoring systems, and AI-based wellness solutions.

### 2.2 Existing Systems
- Ayurveda apps provide questionnaires and general recommendations.
- Posture applications use sensors or mobile applications.
- AI wellness tools provide suggestions but often lack posture monitoring.

### 2.3 Limitations
Existing systems have limited integration, personalization, privacy controls, and offline support.

### 2.4 Problem Identification
A single platform is needed for Ayurvedic assessment and real-time posture monitoring.

### 2.5 Final Problem Statement
To develop a Flask-based wellness application combining Dosha prediction, personalized recommendations, and webcam-based posture monitoring.

## Chapter 3: Scope of the Project

### 3.1 Scope
The system includes authentication, Dosha assessment, recommendations, posture detection, and report generation.

### 3.2 Main Features
- User registration and login.
- Dosha questionnaire and prediction.
- Personalized food and lifestyle suggestions.
- Live posture monitoring.
- Optional AI-generated recommendations.
- Session and assessment storage.

### 3.3 Advantages
- Easy to access through a browser.
- Requires only a webcam.
- Combines Ayurveda and posture monitoring.
- Stores data locally.

### 3.4 Limitations
- Accuracy depends on webcam quality.
- Dosha prediction uses rule-based scoring.
- Gemini requires internet access and an API key.
- The application is not a medical diagnostic tool.

## Chapter 4: Methodology / Approach

### 4.1 System Architecture
The system uses three layers:
1. Presentation Layer – HTML, CSS and JavaScript.
2. Application Layer – Flask and Python.
3. Database Layer – SQLite.

MediaPipe Pose handles posture detection, while Gemini optionally improves recommendations.

### 4.2 Technologies Used
- Python and Flask
- SQLite
- HTML, CSS and JavaScript
- MediaPipe Pose
- Google Gemini API
- Git

### 4.3 Development Methodology
The project follows the Waterfall Model:

Requirements → Design → Implementation → Testing → Deployment.

### 4.4 System Workflow
1. User registers or logs in.
2. Completes the Dosha questionnaire.
3. System calculates Dosha scores.
4. Displays personalized recommendations.
5. User opens the posture monitoring module.
6. Webcam captures posture information.
7. MediaPipe analyzes body landmarks and displays feedback.
8. Results are stored in SQLite.

## Chapter 5: System Design and Implementation

### 5.1 System Design
Flask manages application routes, authentication, and database operations. JavaScript handles frontend interactions and posture monitoring.

### 5.2 Main Modules

**1. Authentication Module:** Handles registration, login, logout, and password hashing.

**2. Assessment Module:** Collects questionnaire responses and calculates Vata, Pitta, and Kapha scores.

**3. Recommendation Module:** Provides personalized wellness suggestions using predefined rules and optional Gemini AI.

**4. Posture Coach Module:** Uses MediaPipe Pose to identify body landmarks, calculate angles, and provide posture feedback.

### 5.3 Database Design
SQLite contains three main tables:
- Users – Stores user information.
- Assessments – Stores questionnaire responses and Dosha results.
- Sessions – Stores login and logout details.

### 5.4 User Interface
The application includes:
- Login and Registration
- Dashboard
- Assessment Page
- Results Page
- Posture Monitoring Page

### 5.5 System Working
Users log in, complete the assessment, view Dosha results, receive recommendations, and use the webcam-based posture coach. Data is stored locally in SQLite.

## Chapter 6: Results and Applications

### 6.1 Result Analysis
Functional testing covers authentication, assessment storage, Dosha calculation, and real-time posture detection.

### 6.2 Output Screens
The application displays login, dashboard, assessment, results, posture monitoring, and logout screens.

### 6.3 Applications
- Personal wellness tracking.
- Workplace posture improvement.
- College wellness programs.
- Physiotherapy support.

### 6.4 Advantages
The system provides accessible wellness guidance, real-time feedback, and local data storage.

## Chapter 7: Conclusion and Future Scope

### 7.1 Conclusion
AyurWell integrates Ayurvedic wellness assessment and posture monitoring into a single web application. It provides personalized recommendations and real-time posture feedback using modern web technologies.

### 7.2 Future Scope
- Multilingual support.
- Mobile application integration.
- Improved AI-based recommendations.
- Wearable device integration.
- Advanced wellness analytics.

## Chapter 8: References

1. Ministry of AYUSH – Ayurveda Guidelines.
2. MediaPipe Pose Documentation.
3. Flask Official Documentation.
4. SQLite Official Documentation.
5. OSHA Ergonomic Guidelines.
6. Research papers on Ayurvedic wellness.

## Proposed Work – Action Plan

1. Requirement analysis and planning.
2. System architecture and diagram design.
3. User authentication and database development.
4. Dosha assessment and prediction.
5. Recommendation module development.
6. Posture monitoring integration.
7. Testing and debugging.
8. Final documentation and deployment.
