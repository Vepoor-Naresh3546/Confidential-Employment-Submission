# Confidential-Employment-Submission
A secure role-based web application for confidential employment reference submission and verification using Flask, Python, TinyDB, authentication, encryption, and audit logging.
# 🔐 Secure-Verify
### Confidential Employment Reference Submission and Verification System

A secure role-based web application built using **Flask** that enables students, training institutes, and employers to securely submit, encrypt, verify, and manage confidential employment references and academic records.

---

## 📖 Overview

Secure-Verify is designed to provide a secure platform for managing employment references and verification requests. The system implements role-based authentication, encrypted document storage, audit logging, and a streamlined verification workflow to ensure confidentiality and data integrity.

---

## ✨ Features

- 🔑 Secure User Authentication
- 👥 Role-Based Access Control
- 📄 Confidential Document Submission
- 🔒 Encryption of Uploaded Files
- 📥 Secure Download of Encrypted Files
- ✅ Employment Reference Verification
- 📊 Verification Status Tracking
- 📝 Audit Logging
- 💾 TinyDB Database Integration
- 🎨 Responsive User Interface

---

## 👤 User Roles

### Student
- Register and Login
- Upload academic documents
- Submit employment reference requests
- Download encrypted documents
- Track verification status
- View submitted requests

### Training Institute
- Login securely
- Upload student records
- Verify certificates
- Respond to verification requests
- Manage encryption secrets
- Download requested files

### Employer (MNC)
- Login securely
- Upload verification documents
- Request employment references
- Download verified documents
- Track verification progress
- Manage secure secrets

---

## 🛠️ Tech Stack

| Category | Technology |
|----------|------------|
| Language | Python 3 |
| Framework | Flask |
| Database | TinyDB |
| Frontend | HTML5, CSS3, JavaScript |
| Authentication | Flask-Login |
| Encryption | Cryptography |
| PDF Generation | FPDF |
| Image Processing | Pillow |
| Data Handling | Pandas, NumPy |

---

## 📂 Project Structure

```
Secure-Verify/
│
├── app.py
├── main.py
├── routes.py
├── database.py
├── encryption.py
├── data/
│   └── database.json
├── static/
│   ├── css/
│   └── js/
├── templates/
│   ├── student/
│   ├── training_institute/
│   ├── mnc/
│   └── base.html
├── uploads/
├── README.md
└── LICENSE
```

---

## ⚙️ Installation

### Clone the repository

```bash
git clone https://github.com/Vepoor-Naresh3546/Confidential-Employment-Submission.git
```

### Navigate to the project

```bash
cd Confidential-Employment-Submission
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the application

```bash
python main.py
```

The application will be available at:

```
http://127.0.0.1:5000
```

---

## 🔄 Workflow

1. User Registration/Login
2. Role Authentication
3. Document Upload
4. File Encryption
5. Secure Storage
6. Verification Request
7. Verification Processing
8. Status Tracking
9. Secure Download

---

## 🔐 Security Features

- Password Authentication
- Role-Based Authorization
- File Encryption
- Secure File Storage
- Audit Logs
- Session Management
- Protected Routes

---

## 📸 Screenshots


```
screenshots/
│
├── login.png
├── dashboard.png
├── upload.png
├── verification.png
```

Then include them like:

```markdown
### Login Page

![Login](screenshots/login.png)
```

---

## 🚀 Future Enhancements

- Email Notifications
- OTP Verification
- Cloud Storage Integration
- Blockchain-Based Verification
- Digital Signature Support
- QR Code Verification
- REST API Support
- Admin Dashboard
- Docker Deployment

---


## 📄 License

This project is licensed under the MIT License.

---

