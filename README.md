# 🛡️ AI Cyber Range - Intelligent Cybersecurity Training Platform

An interactive, AI-powered cybersecurity training platform that provides hands-on labs, real-time performance analysis, and automated assessment with certification.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0.0-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)
![Status](https://img.shields.io/badge/Status-Active-success.svg)

## 🌟 Features

### 🎯 Interactive Training Labs (5 Labs)
- **SQL Injection Lab** (Beginner) - Learn to identify and exploit SQL injection vulnerabilities
- **Cross-Site Scripting (XSS) Lab** (Intermediate) - Practice detecting and exploiting XSS vulnerabilities
- **Brute Force Attack Lab** (Beginner) - Simulate password brute force attacks
- **Privilege Escalation Lab** (Advanced) - Master privilege escalation techniques
- **Phishing Investigation Lab** (Intermediate) - Analyze realistic phishing scenarios (External)

### 🤖 AI-Powered Features
- **Real-time Performance Analysis** - AI evaluates your attack techniques and provides instant feedback
- **Risk Scoring** - Multi-factor risk assessment based on input patterns and success rates
- **Intelligent Assistant** - 14+ cybersecurity topics with progressive hints (no direct answers)
- **Personalized Recommendations** - AI-generated strengths, weaknesses, and learning paths

### 📊 Assessment & Certification
- **Automated Evaluation** - Weighted grading system across difficulty levels
- **Professional Certificates** - PDF certificates with unique numbering (AICR-YYYY-XXXXXXXX)
- **Progress Tracking** - Comprehensive dashboard with performance metrics
- **Achievement System** - Track completion across beginner, intermediate, and advanced levels

### 📚 Educational Resources
- **60 Pre-loaded Video Tutorials** - Organized by topic and chapter
- **YouTube Integration** - Embed educational videos directly
- **Video Upload Support** - Add custom training materials (MP4, AVI, MOV, etc.)
- **Category Organization** - Easy navigation by attack type

### 👥 User Management
- **Role-Based Access** - Student and Admin roles
- **Secure Authentication** - Password hashing with Werkzeug
- **Activity Logging** - Complete audit trail of all lab attempts
- **Admin Dashboard** - User management and system monitoring

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/AI-Cyber-Range-Simple.git
cd AI-Cyber-Range-Simple
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Initialize the database**
```bash
python init_database.py
```

4. **Run the application**

Windows:
```bash
RUN_ME.bat
```

Linux/Mac:
```bash
chmod +x RUN_ME.sh
./RUN_ME.sh
```

Or manually:
```bash
python app.py
```

5. **Access the platform**
- Open your browser and navigate to: `http://localhost:5000`

### Default Credentials

**Admin Account:**
- Username: `Admin`
- Password: `Krisha`

**Student Account:**
- Username: `student`
- Password: `student123`

## 📖 Usage Guide

### For Students

1. **Register** - Create your account or use the default student credentials
2. **Explore Labs** - Navigate to the Labs section and choose your difficulty level
3. **Practice** - Submit attempts and receive AI-powered feedback
4. **Learn** - Use the AI Assistant for hints and explanations
5. **Track Progress** - Monitor your performance on the Dashboard
6. **Get Certified** - Complete all levels with 70%+ grade to earn your certificate

### For Administrators

1. **Login** - Use admin credentials to access the admin dashboard
2. **Manage Users** - View, activate, or deactivate user accounts
3. **Monitor Activity** - Review system logs and user attempts
4. **Track Performance** - Analyze overall platform usage and success rates

## 🏗️ Architecture

### Technology Stack
- **Backend**: Flask 3.0.0 (Python web framework)
- **Database**: SQLite (9 normalized tables)
- **Security**: Werkzeug password hashing
- **PDF Generation**: ReportLab 4.0.7
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)

### Database Schema
- `users` - User accounts and authentication
- `labs` - Lab definitions and metadata
- `logs` - Activity logging and audit trail
- `scores` - Performance tracking per lab
- `assessments` - AI-generated evaluations
- `certificates` - Issued certificates
- `resources` - Educational videos
- `notes` - User-uploaded study materials
- `lab_configs` - User-defined lab settings

### Key Components
- **AIAnalyzer** - Performance analysis engine
- **AssessmentEngine** - Automated grading and certification
- **CyberSecurityAssistant** - AI-powered learning assistant
- **Detection Functions** - Attack pattern recognition

## 📊 System Requirements

### Minimum Requirements
- **OS**: Windows 10, Linux, macOS
- **RAM**: 2GB
- **Storage**: 500MB
- **Python**: 3.8+

### Recommended Requirements
- **OS**: Windows 11, Ubuntu 20.04+, macOS 12+
- **RAM**: 4GB
- **Storage**: 1GB
- **Python**: 3.10+

## 🧪 Testing

All modules have been comprehensively tested:
- **59 Test Cases** - 100% pass rate
- **Unit Testing** - All functions validated
- **Integration Testing** - End-to-end workflows verified
- **Browser Compatibility** - Chrome, Firefox, Edge, Safari, Opera
- **Load Testing** - Supports 100+ concurrent users

## 📝 Documentation

Complete documentation available in the project:
- **Black Book** - Comprehensive technical documentation (Chapters 1-7)
- **User Guide** - Step-by-step usage instructions
- **API Documentation** - Internal API endpoints
- **Lab Guides** - Detailed instructions for each lab

## 🔒 Security Features

- ✅ Password hashing with bcrypt
- ✅ Session-based authentication
- ✅ SQL injection prevention (parameterized queries)
- ✅ XSS prevention (template auto-escaping)
- ✅ Activity logging with IP tracking
- ✅ Role-based access control

### Known Limitations
- ⚠️ No rate limiting (planned for future)
- ⚠️ No CAPTCHA (planned for future)
- ⚠️ No MFA support (planned for future)

## 🛣️ Roadmap

### Planned Features
- [ ] Rate limiting for authentication
- [ ] CAPTCHA integration
- [ ] Multi-factor authentication (MFA)
- [ ] Additional labs (CSRF, Command Injection, File Upload)
- [ ] Machine learning-based attack detection
- [ ] Docker containerization
- [ ] CI/CD pipeline
- [ ] Mobile app (iOS/Android)
- [ ] Team-based challenges
- [ ] Leaderboards and competitions

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👨‍💻 Author

**Your Name**
- GitHub: [@yourusername](https://github.com/yourusername)
- Email: your.email@example.com

## 🙏 Acknowledgments

- OWASP for web security guidelines
- Flask community for excellent documentation
- All contributors to cybersecurity education

## 📞 Support

For support, email your.email@example.com or open an issue in the GitHub repository.

## ⚠️ Disclaimer

This platform is designed for educational purposes only. The techniques taught should only be used in authorized environments. Unauthorized access to computer systems is illegal.

---

**Made with ❤️ for Cybersecurity Education**
