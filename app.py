"""
AI Cyber Range - Flask Application
Simple Python-based cybersecurity training platform
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime
import os
import re
import json
from io import BytesIO
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

# Database setup
DATABASE = 'cyber_range.db'

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE, timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with schema"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'student',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    # Labs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS labs (
            lab_id INTEGER PRIMARY KEY AUTOINCREMENT,
            lab_name TEXT NOT NULL,
            lab_type TEXT NOT NULL,
            description TEXT,
            difficulty TEXT DEFAULT 'beginner',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            lab_id INTEGER NOT NULL,
            action_type TEXT NOT NULL,
            input_data TEXT,
            result TEXT,
            risk_level TEXT DEFAULT 'low',
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ip_address TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (lab_id) REFERENCES labs(lab_id)
        )
    ''')
    
    # Scores table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scores (
            score_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            lab_id INTEGER NOT NULL,
            attempts INTEGER DEFAULT 0,
            successful_attempts INTEGER DEFAULT 0,
            risk_score REAL DEFAULT 0.0,
            performance_score REAL DEFAULT 0.0,
            feedback TEXT,
            last_attempt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (lab_id) REFERENCES labs(lab_id),
            UNIQUE(user_id, lab_id)
        )
    ''')
    
    # Assessments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS assessments (
            assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            overall_grade REAL DEFAULT 0.0,
            beginner_score REAL DEFAULT 0.0,
            intermediate_score REAL DEFAULT 0.0,
            advanced_score REAL DEFAULT 0.0,
            beginner_completed BOOLEAN DEFAULT 0,
            intermediate_completed BOOLEAN DEFAULT 0,
            advanced_completed BOOLEAN DEFAULT 0,
            total_labs_completed INTEGER DEFAULT 0,
            total_attempts INTEGER DEFAULT 0,
            success_rate REAL DEFAULT 0.0,
            ai_evaluation TEXT,
            strengths TEXT,
            weaknesses TEXT,
            recommendations TEXT,
            certificate_eligible BOOLEAN DEFAULT 0,
            assessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            UNIQUE(user_id)
        )
    ''')
    
    # Certificates table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS certificates (
            certificate_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            certificate_number TEXT UNIQUE NOT NULL,
            issue_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            final_grade REAL NOT NULL,
            skills_mastered TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Resources table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS resources (
            resource_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            video_url TEXT,
            description TEXT,
            category TEXT DEFAULT 'general',
            video_type TEXT DEFAULT 'youtube',
            file_path TEXT,
            file_size INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Notes table (for file uploads)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notes (
            note_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_type TEXT NOT NULL,
            file_size INTEGER,
            category TEXT DEFAULT 'general',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Lab Configurations table (for user-defined lab settings)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lab_configs (
            config_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            lab_type TEXT NOT NULL,
            config_key TEXT NOT NULL,
            config_value TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            UNIQUE(user_id, lab_type, config_key)
        )
    ''')
    
    # Migration: Check if notes table has correct columns
    try:
        cursor.execute("PRAGMA table_info(notes)")
        columns = [col[1] for col in cursor.fetchall()]
        
        # If old schema (content column exists), drop and recreate
        if 'content' in columns and 'filename' not in columns:
            cursor.execute('DROP TABLE IF EXISTS notes')
            cursor.execute('''
                CREATE TABLE notes (
                    note_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    file_size INTEGER,
                    category TEXT DEFAULT 'general',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')
            print(" Notes table migrated to file upload schema")
    except Exception as e:
        print(f"Migration check: {e}")
    
    # Migration: Check if resources table has video_type column
    try:
        cursor.execute("PRAGMA table_info(resources)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'video_type' not in columns:
            # Add missing columns
            cursor.execute('ALTER TABLE resources ADD COLUMN video_type TEXT DEFAULT "youtube"')
            cursor.execute('ALTER TABLE resources ADD COLUMN file_path TEXT')
            cursor.execute('ALTER TABLE resources ADD COLUMN file_size INTEGER')
            print(" Resources table migrated to support video uploads")
    except Exception as e:
        print(f"Resources migration check: {e}")
    
    # Insert default resources
    cursor.execute('SELECT COUNT(*) FROM resources')
    if cursor.fetchone()[0] == 0:
        default_resources = [
            # SQL Injection - Chapter 1: Basics
            (1, 'SQL Injection Ch1: Introduction', 'https://www.youtube.com/embed/ciNHn38EyRc', 'What is SQL injection?', 'sql_injection'),
            (1, 'SQL Injection Ch1: Database Fundamentals', 'https://www.youtube.com/embed/_jKylhJtPmI', 'How databases work', 'sql_injection'),
            (1, 'SQL Injection Ch1: SQL Basics', 'https://www.youtube.com/embed/9Pzj7Aj25lw', 'Essential SQL commands', 'sql_injection'),
            (1, 'SQL Injection Ch1: Finding Vulnerabilities', 'https://www.youtube.com/embed/1nJgupaUPEQ', 'Identifying injection points', 'sql_injection'),
            (1, 'SQL Injection Ch1: Error-Based SQLi', 'https://www.youtube.com/embed/x4HlEsWKXR0', 'Exploiting error messages', 'sql_injection'),
            # SQL Injection - Chapter 2: Advanced
            (1, 'SQL Injection Ch2: Union-Based Attacks', 'https://www.youtube.com/embed/JNTCZXgwRYo', 'Using UNION to extract data', 'sql_injection'),
            (1, 'SQL Injection Ch2: Blind SQL Injection', 'https://www.youtube.com/embed/8Ky7hYcWLh4', 'Exploiting without errors', 'sql_injection'),
            (1, 'SQL Injection Ch2: Time-Based Blind', 'https://www.youtube.com/embed/W5Z7nleSiMo', 'Using time delays', 'sql_injection'),
            (1, 'SQL Injection Ch2: Boolean-Based Blind', 'https://www.youtube.com/embed/bRW7dHZLPYE', 'True/false exploitation', 'sql_injection'),
            (1, 'SQL Injection Ch2: Bypassing WAF', 'https://www.youtube.com/embed/nVj8MUKkzQk', 'Evading firewalls', 'sql_injection'),
            # SQL Injection - Chapter 3: Tools & Defense
            (1, 'SQL Injection Ch3: SQLMap Tutorial', 'https://www.youtube.com/embed/nVj8MUKkzQk', 'Automated exploitation', 'sql_injection'),
            (1, 'SQL Injection Ch3: Manual Testing', 'https://www.youtube.com/embed/ciNHn38EyRc', 'Manual vs automated', 'sql_injection'),
            (1, 'SQL Injection Ch3: Prevention Methods', 'https://www.youtube.com/embed/ciNHn38EyRc', 'Secure coding practices', 'sql_injection'),
            (1, 'SQL Injection Ch3: Prepared Statements', 'https://www.youtube.com/embed/ciNHn38EyRc', 'Parameterized queries', 'sql_injection'),
            (1, 'SQL Injection Ch3: Case Studies', 'https://www.youtube.com/embed/ciNHn38EyRc', 'Real-world breaches', 'sql_injection'),
            
            # XSS - Chapter 1: Fundamentals
            (1, 'XSS Ch1: Introduction to XSS', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'What is Cross-Site Scripting?', 'xss'),
            (1, 'XSS Ch1: JavaScript Basics', 'https://www.youtube.com/embed/W6NZfCO5SIk', 'Essential JavaScript', 'xss'),
            (1, 'XSS Ch1: DOM Manipulation', 'https://www.youtube.com/embed/ns1LX6mEvyM', 'Understanding the DOM', 'xss'),
            (1, 'XSS Ch1: Finding XSS Bugs', 'https://www.youtube.com/embed/EoaDgUgS6QA', 'Identifying vulnerabilities', 'xss'),
            (1, 'XSS Ch1: Reflected XSS', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Non-persistent attacks', 'xss'),
            # XSS - Chapter 2: Attack Types
            (1, 'XSS Ch2: Stored XSS', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Persistent XSS attacks', 'xss'),
            (1, 'XSS Ch2: DOM-Based XSS', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Client-side vulnerabilities', 'xss'),
            (1, 'XSS Ch2: Cookie Stealing', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Session hijacking', 'xss'),
            (1, 'XSS Ch2: Keylogging', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Capturing user input', 'xss'),
            (1, 'XSS Ch2: Phishing via XSS', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Fake login forms', 'xss'),
            # XSS - Chapter 3: Defense
            (1, 'XSS Ch3: Filter Bypass', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Evading sanitization', 'xss'),
            (1, 'XSS Ch3: BeEF Framework', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Browser exploitation', 'xss'),
            (1, 'XSS Ch3: Content Security Policy', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'CSP headers', 'xss'),
            (1, 'XSS Ch3: Input Validation', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Secure coding', 'xss'),
            (1, 'XSS Ch3: Real-World Examples', 'https://www.youtube.com/embed/L5l9lSnNMxg', 'Famous XSS attacks', 'xss'),
            
            # Brute Force - Chapter 1: Basics
            (1, 'Brute Force Ch1: Introduction', 'https://www.youtube.com/embed/7U-RbOKanYs', 'What is brute forcing?', 'brute_force'),
            (1, 'Brute Force Ch1: Password Basics', 'https://www.youtube.com/embed/7U-RbOKanYs', 'How passwords work', 'brute_force'),
            (1, 'Brute Force Ch1: Dictionary Attacks', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Using wordlists', 'brute_force'),
            (1, 'Brute Force Ch1: Hash Cracking', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Breaking password hashes', 'brute_force'),
            (1, 'Brute Force Ch1: Rainbow Tables', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Precomputed hashes', 'brute_force'),
            # Brute Force - Chapter 2: Tools
            (1, 'Brute Force Ch2: Hydra Tutorial', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Using THC Hydra', 'brute_force'),
            (1, 'Brute Force Ch2: John the Ripper', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Password cracking tool', 'brute_force'),
            (1, 'Brute Force Ch2: Hashcat Guide', 'https://www.youtube.com/embed/7U-RbOKanYs', 'GPU-accelerated cracking', 'brute_force'),
            (1, 'Brute Force Ch2: Medusa Tool', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Network login cracker', 'brute_force'),
            (1, 'Brute Force Ch2: Custom Scripts', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Writing your own tools', 'brute_force'),
            # Brute Force - Chapter 3: Defense
            (1, 'Brute Force Ch3: Rate Limiting', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Preventing attacks', 'brute_force'),
            (1, 'Brute Force Ch3: Account Lockout', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Security policies', 'brute_force'),
            (1, 'Brute Force Ch3: CAPTCHA Systems', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Bot prevention', 'brute_force'),
            (1, 'Brute Force Ch3: Strong Passwords', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Password policies', 'brute_force'),
            (1, 'Brute Force Ch3: MFA Implementation', 'https://www.youtube.com/embed/7U-RbOKanYs', 'Multi-factor auth', 'brute_force'),
            
            # Privilege Escalation - Chapter 1: Linux
            (1, 'Priv Esc Ch1: Linux Introduction', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Linux privilege escalation', 'privilege_escalation'),
            (1, 'Priv Esc Ch1: SUID Binaries', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Exploiting SUID files', 'privilege_escalation'),
            (1, 'Priv Esc Ch1: Sudo Misconfigurations', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Sudo vulnerabilities', 'privilege_escalation'),
            (1, 'Priv Esc Ch1: Kernel Exploits', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Kernel vulnerabilities', 'privilege_escalation'),
            (1, 'Priv Esc Ch1: Cron Jobs', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Scheduled task abuse', 'privilege_escalation'),
            # Privilege Escalation - Chapter 2: Windows
            (1, 'Priv Esc Ch2: Windows Introduction', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Windows privilege escalation', 'privilege_escalation'),
            (1, 'Priv Esc Ch2: Token Impersonation', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Stealing access tokens', 'privilege_escalation'),
            (1, 'Priv Esc Ch2: UAC Bypass', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Bypassing User Account Control', 'privilege_escalation'),
            (1, 'Priv Esc Ch2: Service Exploits', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Windows service abuse', 'privilege_escalation'),
            (1, 'Priv Esc Ch2: Registry Exploits', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Registry vulnerabilities', 'privilege_escalation'),
            # Privilege Escalation - Chapter 3: Advanced
            (1, 'Priv Esc Ch3: Enumeration Scripts', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'LinPEAS and WinPEAS', 'privilege_escalation'),
            (1, 'Priv Esc Ch3: Container Escapes', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Docker breakouts', 'privilege_escalation'),
            (1, 'Priv Esc Ch3: Path Hijacking', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'PATH variable abuse', 'privilege_escalation'),
            (1, 'Priv Esc Ch3: DLL Hijacking', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'DLL injection attacks', 'privilege_escalation'),
            (1, 'Priv Esc Ch3: Defense Strategies', 'https://www.youtube.com/embed/ZTnwg3qCdVM', 'Preventing escalation', 'privilege_escalation')
        ]
        cursor.executemany('INSERT INTO resources (user_id, title, video_url, description, category) VALUES (?, ?, ?, ?, ?)', default_resources)
    
    # Insert default labs
    labs = [
        ('SQL Injection Lab', 'sql_injection', 'Learn to identify and exploit SQL injection vulnerabilities', 'beginner'),
        ('Cross-Site Scripting Lab', 'xss', 'Practice detecting and exploiting XSS vulnerabilities', 'intermediate'),
        ('Brute Force Attack Lab', 'brute_force', 'Simulate password brute force attacks', 'beginner'),
        ('Privilege Escalation Lab', 'privilege_escalation', 'Learn privilege escalation techniques', 'advanced')
    ]
    
    cursor.execute('SELECT COUNT(*) FROM labs')
    if cursor.fetchone()[0] == 0:
        cursor.executemany('INSERT INTO labs (lab_name, lab_type, description, difficulty) VALUES (?, ?, ?, ?)', labs)
    
    # Insert default users
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        admin_hash = generate_password_hash('admin123')
        student_hash = generate_password_hash('student123')
        cursor.execute('INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)',
                      ('admin', 'admin@cybersec.com', admin_hash, 'admin'))
        cursor.execute('INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)',
                      ('student', 'student@cybersec.com', student_hash, 'student'))
    
    conn.commit()
    conn.close()

# AI Analyzer
class AIAnalyzer:
    @staticmethod
    def analyze_performance(user_id, lab_id, input_data, is_successful, total_attempts, successful_attempts):
        """Analyze user performance and generate feedback"""
        risk_score = AIAnalyzer.calculate_risk_score(input_data, total_attempts, successful_attempts)
        performance_score = AIAnalyzer.calculate_performance_score(total_attempts, successful_attempts, risk_score)
        feedback = AIAnalyzer.generate_feedback(risk_score, performance_score, total_attempts)
        
        return {
            'risk_score': risk_score,
            'performance_score': performance_score,
            'feedback': feedback,
            'risk_level': AIAnalyzer.get_risk_level(risk_score)
        }
    
    @staticmethod
    def calculate_risk_score(input_data, total_attempts, successful_attempts):
        risk = 0.0
        
        # Factor 1: Number of attempts
        if total_attempts > 10:
            risk += 30.0
        elif total_attempts > 5:
            risk += 20.0
        else:
            risk += 10.0
        
        # Factor 2: Success rate
        success_rate = successful_attempts / total_attempts if total_attempts > 0 else 0
        if success_rate > 0.7:
            risk += 40.0
        elif success_rate > 0.4:
            risk += 25.0
        else:
            risk += 10.0
        
        # Factor 3: Input pattern analysis
        if input_data:
            if AIAnalyzer.contains_sql_injection(input_data):
                risk += 15.0
            if AIAnalyzer.contains_xss(input_data):
                risk += 15.0
            if len(input_data) > 100:
                risk += 10.0
        
        return min(risk, 100.0)
    
    @staticmethod
    def calculate_performance_score(total_attempts, successful_attempts, risk_score):
        performance = 0.0
        
        # Base score from success rate
        success_rate = successful_attempts / total_attempts if total_attempts > 0 else 0
        performance += success_rate * 50.0
        
        # Efficiency bonus
        if total_attempts <= 3:
            performance += 30.0
        elif total_attempts <= 5:
            performance += 20.0
        elif total_attempts <= 10:
            performance += 10.0
        
        # Risk score contribution
        performance += (risk_score / 100.0) * 20.0
        
        return min(performance, 100.0)
    
    @staticmethod
    def generate_feedback(risk_score, performance_score, attempts):
        feedback = []
        
        # Risk assessment
        if risk_score >= 70:
            feedback.append("HIGH RISK: Advanced attack patterns detected.")
        elif risk_score >= 40:
            feedback.append("MEDIUM RISK: Moderate attack sophistication.")
        else:
            feedback.append("LOW RISK: Basic attack patterns.")
        
        # Performance assessment
        if performance_score >= 80:
            feedback.append("Excellent performance! You demonstrate strong understanding of the attack vectors.")
        elif performance_score >= 60:
            feedback.append("Good performance. Continue practicing to improve your skills.")
        elif performance_score >= 40:
            feedback.append("Fair performance. Review the concepts and try different approaches.")
        else:
            feedback.append("Needs improvement. Study the attack methodology and try again.")
        
        # Attempt-based feedback
        if attempts > 10:
            feedback.append("Consider reviewing the lab instructions to optimize your approach.")
        elif attempts <= 3:
            feedback.append("Efficient execution with minimal attempts!")
        
        return " ".join(feedback)
    
    @staticmethod
    def contains_sql_injection(input_data):
        patterns = ["'", "OR", "1=1", "--", "DROP", "SELECT", "UNION", "INSERT"]
        return any(pattern in input_data.upper() for pattern in patterns)
    
    @staticmethod
    def contains_xss(input_data):
        patterns = ["<script", "javascript:", "onerror", "onload", "alert(", "<img"]
        return any(pattern in input_data.lower() for pattern in patterns)
    
    @staticmethod
    def get_risk_level(risk_score):
        if risk_score >= 70:
            return 'high'
        elif risk_score >= 40:
            return 'medium'
        else:
            return 'low'

# AI Assessment Engine
class AssessmentEngine:
    """AI-powered assessment and grading system"""
    
    PASSING_GRADE = 70.0  # Minimum grade for certificate eligibility
    
    @staticmethod
    def evaluate_student(user_id):
        """Comprehensive AI evaluation of student performance"""
        conn = get_db()
        cursor = conn.cursor()
        
        # Get all lab scores
        cursor.execute('''
            SELECT s.*, l.lab_name, l.difficulty 
            FROM scores s
            JOIN labs l ON s.lab_id = l.lab_id
            WHERE s.user_id = ?
        ''', (user_id,))
        scores = cursor.fetchall()
        
        # Get all logs
        cursor.execute('''
            SELECT COUNT(*) as total_attempts,
                   SUM(CASE WHEN result = 'success' THEN 1 ELSE 0 END) as successful
            FROM logs WHERE user_id = ?
        ''', (user_id,))
        log_stats = cursor.fetchone()
        
        if not scores or len(scores) == 0:
            conn.close()
            return {
                'overall_grade': 0.0,
                'certificate_eligible': False,
                'message': 'No lab attempts found. Complete labs to get assessed.'
            }
        
        # Calculate scores by difficulty level
        beginner_scores = []
        intermediate_scores = []
        advanced_scores = []
        
        for score in scores:
            perf_score = score['performance_score']
            difficulty = score['difficulty']
            
            if difficulty == 'beginner':
                beginner_scores.append(perf_score)
            elif difficulty == 'intermediate':
                intermediate_scores.append(perf_score)
            elif difficulty == 'advanced':
                advanced_scores.append(perf_score)
        
        # Calculate average scores
        beginner_avg = sum(beginner_scores) / len(beginner_scores) if beginner_scores else 0
        intermediate_avg = sum(intermediate_scores) / len(intermediate_scores) if intermediate_scores else 0
        advanced_avg = sum(advanced_scores) / len(advanced_scores) if advanced_scores else 0
        
        # Check completion
        beginner_completed = len(beginner_scores) >= 2  # SQL Injection, Brute Force
        intermediate_completed = len(intermediate_scores) >= 1  # XSS
        advanced_completed = len(advanced_scores) >= 1  # Privilege Escalation
        
        # Calculate overall grade (weighted by difficulty)
        overall_grade = (
            (beginner_avg * 0.3) +
            (intermediate_avg * 0.3) +
            (advanced_avg * 0.4)
        )
        
        # Success rate
        total_attempts = log_stats['total_attempts'] or 0
        successful = log_stats['successful'] or 0
        success_rate = (successful / total_attempts * 100) if total_attempts > 0 else 0
        
        # AI Evaluation
        ai_evaluation = AssessmentEngine.generate_evaluation(
            overall_grade, beginner_avg, intermediate_avg, advanced_avg,
            beginner_completed, intermediate_completed, advanced_completed,
            success_rate, total_attempts
        )
        
        # Identify strengths and weaknesses
        strengths = AssessmentEngine.identify_strengths(
            beginner_avg, intermediate_avg, advanced_avg, success_rate
        )
        weaknesses = AssessmentEngine.identify_weaknesses(
            beginner_avg, intermediate_avg, advanced_avg, success_rate
        )
        recommendations = AssessmentEngine.generate_recommendations(
            beginner_completed, intermediate_completed, advanced_completed,
            beginner_avg, intermediate_avg, advanced_avg
        )
        
        # Certificate eligibility
        all_levels_completed = beginner_completed and intermediate_completed and advanced_completed
        certificate_eligible = overall_grade >= AssessmentEngine.PASSING_GRADE and all_levels_completed
        
        # Save assessment
        cursor.execute('''
            INSERT OR REPLACE INTO assessments 
            (user_id, overall_grade, beginner_score, intermediate_score, advanced_score,
             beginner_completed, intermediate_completed, advanced_completed,
             total_labs_completed, total_attempts, success_rate,
             ai_evaluation, strengths, weaknesses, recommendations, certificate_eligible)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, overall_grade, beginner_avg, intermediate_avg, advanced_avg,
              beginner_completed, intermediate_completed, advanced_completed,
              len(scores), total_attempts, success_rate,
              ai_evaluation, strengths, weaknesses, recommendations, certificate_eligible))
        
        conn.commit()
        conn.close()
        
        return {
            'overall_grade': overall_grade,
            'beginner_score': beginner_avg,
            'intermediate_score': intermediate_avg,
            'advanced_score': advanced_avg,
            'beginner_completed': beginner_completed,
            'intermediate_completed': intermediate_completed,
            'advanced_completed': advanced_completed,
            'total_labs_completed': len(scores),
            'total_attempts': total_attempts,
            'success_rate': success_rate,
            'ai_evaluation': ai_evaluation,
            'strengths': strengths,
            'weaknesses': weaknesses,
            'recommendations': recommendations,
            'certificate_eligible': certificate_eligible
        }
    
    @staticmethod
    def generate_evaluation(overall_grade, beginner, intermediate, advanced,
                           b_complete, i_complete, a_complete, success_rate, attempts):
        """Generate AI evaluation text"""
        evaluation = []
        
        # Overall performance
        if overall_grade >= 90:
            evaluation.append("Outstanding Performance! You have demonstrated exceptional mastery of cybersecurity concepts.")
        elif overall_grade >= 80:
            evaluation.append("Excellent Work! You show strong understanding of attack techniques and methodologies.")
        elif overall_grade >= 70:
            evaluation.append("Good Performance! You have a solid grasp of fundamental cybersecurity skills.")
        elif overall_grade >= 60:
            evaluation.append("Fair Performance. You understand basic concepts but need more practice.")
        else:
            evaluation.append("Needs Improvement. Focus on understanding core concepts and practice more.")
        
        # Level-specific feedback
        if b_complete and beginner >= 80:
            evaluation.append("Beginner Level: Mastered foundational attacks (SQL Injection, Brute Force).")
        elif b_complete:
            evaluation.append("Beginner Level: Completed but needs refinement in execution.")
        else:
            evaluation.append("Beginner Level: Not completed. Focus on SQL Injection and Brute Force labs.")
        
        if i_complete and intermediate >= 80:
            evaluation.append("Intermediate Level: Excellent understanding of XSS attacks.")
        elif i_complete:
            evaluation.append("Intermediate Level: Completed but could improve technique.")
        else:
            evaluation.append("Intermediate Level: Not completed. Practice XSS attack methods.")
        
        if a_complete and advanced >= 80:
            evaluation.append("Advanced Level: Strong grasp of privilege escalation techniques.")
        elif a_complete:
            evaluation.append("Advanced Level: Completed but needs more advanced practice.")
        else:
            evaluation.append("Advanced Level: Not completed. Study privilege escalation methods.")
        
        # Success rate feedback
        if success_rate >= 70:
            evaluation.append(f"Efficiency: Excellent success rate ({success_rate:.1f}%) with {attempts} attempts.")
        elif success_rate >= 50:
            evaluation.append(f"Efficiency: Good success rate ({success_rate:.1f}%) - keep practicing!")
        else:
            evaluation.append(f"Efficiency: Low success rate ({success_rate:.1f}%) - review techniques and try again.")
        
        return " ".join(evaluation)
    
    @staticmethod
    def identify_strengths(beginner, intermediate, advanced, success_rate):
        """Identify student's strengths"""
        strengths = []
        
        if beginner >= 80:
            strengths.append("Strong foundation in basic attacks (SQL Injection, Brute Force)")
        if intermediate >= 80:
            strengths.append("Excellent XSS exploitation skills")
        if advanced >= 80:
            strengths.append("Advanced privilege escalation mastery")
        if success_rate >= 70:
            strengths.append("High efficiency and accuracy in attack execution")
        
        if max(beginner, intermediate, advanced) == beginner and beginner > 70:
            strengths.append("Particularly strong in beginner-level attacks")
        elif max(beginner, intermediate, advanced) == intermediate and intermediate > 70:
            strengths.append("Excels at intermediate complexity attacks")
        elif max(beginner, intermediate, advanced) == advanced and advanced > 70:
            strengths.append("Shows aptitude for advanced techniques")
        
        if not strengths:
            strengths.append("Demonstrates willingness to learn and practice")
        
        return " | ".join(strengths)
    
    @staticmethod
    def identify_weaknesses(beginner, intermediate, advanced, success_rate):
        """Identify areas for improvement"""
        weaknesses = []
        
        if beginner < 60:
            weaknesses.append("Needs more practice with basic attack techniques")
        if intermediate < 60:
            weaknesses.append("XSS concepts require additional study")
        if advanced < 60:
            weaknesses.append("Privilege escalation needs more attention")
        if success_rate < 50:
            weaknesses.append("Low success rate indicates need for better technique understanding")
        
        if min(beginner, intermediate, advanced) == beginner and beginner < 70:
            weaknesses.append("Foundational skills need strengthening")
        elif min(beginner, intermediate, advanced) == intermediate and intermediate < 70:
            weaknesses.append("Intermediate-level attacks need more practice")
        elif min(beginner, intermediate, advanced) == advanced and advanced < 70:
            weaknesses.append("Advanced techniques require deeper study")
        
        if not weaknesses:
            weaknesses.append("Continue practicing to maintain and improve skills")
        
        return " | ".join(weaknesses)
    
    @staticmethod
    def generate_recommendations(b_complete, i_complete, a_complete, b_score, i_score, a_score):
        """Generate personalized recommendations"""
        recommendations = []
        
        # Completion recommendations
        if not b_complete:
            recommendations.append("Complete all beginner labs (SQL Injection, Brute Force)")
        if not i_complete:
            recommendations.append("Complete the XSS lab to progress")
        if not a_complete:
            recommendations.append("Complete the Privilege Escalation lab")
        
        # Score improvement recommendations
        if b_score < 70:
            recommendations.append("Review SQL injection and brute force fundamentals")
        if i_score < 70:
            recommendations.append("Study XSS attack vectors and payloads")
        if a_score < 70:
            recommendations.append("Learn more about privilege escalation techniques")
        
        # General recommendations
        if b_complete and i_complete and a_complete:
            if min(b_score, i_score, a_score) < 80:
                recommendations.append("Retry labs to improve scores and understanding")
            recommendations.append("Use the AI Assistant for advanced techniques")
            recommendations.append("Review defense methods to understand both sides")
        
        if not recommendations:
            recommendations.append("Excellent work! Keep practicing to maintain your skills")
        
        return " | ".join(recommendations)
    
    @staticmethod
    def generate_certificate(user_id):
        """Generate certificate for eligible students"""
        conn = get_db()
        cursor = conn.cursor()
        
        # Check if already has certificate
        cursor.execute('SELECT * FROM certificates WHERE user_id = ?', (user_id,))
        existing = cursor.fetchone()
        
        if existing:
            conn.close()
            return {
                'success': False,
                'message': 'Certificate already issued',
                'certificate_number': existing['certificate_number']
            }
        
        # Get assessment
        cursor.execute('SELECT * FROM assessments WHERE user_id = ?', (user_id,))
        assessment = cursor.fetchone()
        
        if not assessment or not assessment['certificate_eligible']:
            conn.close()
            return {
                'success': False,
                'message': 'Not eligible for certificate. Complete all levels with 70%+ grade.'
            }
        
        # Get user info
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = cursor.fetchone()
        
        # Generate certificate number
        import random
        import string
        cert_number = f"AICR-{datetime.now().year}-{''.join(random.choices(string.ascii_uppercase + string.digits, k=8))}"
        
        # Identify mastered skills
        skills = []
        if assessment['beginner_score'] >= 70:
            skills.append("SQL Injection")
            skills.append("Brute Force Attacks")
        if assessment['intermediate_score'] >= 70:
            skills.append("Cross-Site Scripting (XSS)")
        if assessment['advanced_score'] >= 70:
            skills.append("Privilege Escalation")
        
        skills_text = ", ".join(skills)
        
        # Create certificate
        cursor.execute('''
            INSERT INTO certificates (user_id, certificate_number, final_grade, skills_mastered)
            VALUES (?, ?, ?, ?)
        ''', (user_id, cert_number, assessment['overall_grade'], skills_text))
        
        conn.commit()
        conn.close()
        
        return {
            'success': True,
            'certificate_number': cert_number,
            'issue_date': datetime.now(),
            'final_grade': assessment['overall_grade'],
            'skills_mastered': skills_text,
            'username': user['username']
        }

# AI Assistant for helping students
class CyberSecurityAssistant:
    """Comprehensive AI Assistant for cybersecurity training - Provides detailed explanations and hints"""
    
    @staticmethod
    def get_response(user_query, lab_context=None):
        """Generate comprehensive AI response based on user query"""
        query_lower = user_query.lower()
        
        # Comprehensive topic detection and routing
        topics = {
            'sql': ['sql', 'injection', 'database', 'query', 'sqli'],
            'xss': ['xss', 'cross-site', 'script', 'javascript', 'html'],
            'brute': ['brute', 'force', 'password', 'crack', 'dictionary'],
            'privilege': ['privilege', 'escalation', 'sudo', 'admin', 'root', 'suid'],
            'network': ['network', 'tcp', 'ip', 'port', 'scan', 'nmap'],
            'crypto': ['crypto', 'encryption', 'hash', 'cipher', 'ssl', 'tls'],
            'malware': ['malware', 'virus', 'trojan', 'ransomware', 'worm'],
            'phishing': ['phishing', 'social', 'engineering', 'email'],
            'firewall': ['firewall', 'iptables', 'filter', 'packet'],
            'web': ['web', 'http', 'https', 'cookie', 'session'],
            'linux': ['linux', 'unix', 'bash', 'shell', 'command'],
            'windows': ['windows', 'powershell', 'cmd', 'registry'],
            'forensics': ['forensic', 'investigation', 'evidence', 'analysis'],
            'pentesting': ['pentest', 'penetration', 'testing', 'ethical', 'hacking']
        }
        
        # Route to appropriate handler
        for topic, keywords in topics.items():
            if any(keyword in query_lower for keyword in keywords):
                if topic == 'sql':
                    return CyberSecurityAssistant.sql_injection_help(query_lower, lab_context)
                elif topic == 'xss':
                    return CyberSecurityAssistant.xss_help(query_lower, lab_context)
                elif topic == 'brute':
                    return CyberSecurityAssistant.brute_force_help(query_lower, lab_context)
                elif topic == 'privilege':
                    return CyberSecurityAssistant.privilege_escalation_help(query_lower, lab_context)
                elif topic == 'network':
                    return CyberSecurityAssistant.network_security_help(query_lower)
                elif topic == 'crypto':
                    return CyberSecurityAssistant.cryptography_help(query_lower)
                elif topic == 'malware':
                    return CyberSecurityAssistant.malware_help(query_lower)
                elif topic == 'phishing':
                    return CyberSecurityAssistant.phishing_help(query_lower)
                elif topic == 'firewall':
                    return CyberSecurityAssistant.firewall_help(query_lower)
                elif topic == 'web':
                    return CyberSecurityAssistant.web_security_help(query_lower)
                elif topic == 'linux':
                    return CyberSecurityAssistant.linux_security_help(query_lower)
                elif topic == 'windows':
                    return CyberSecurityAssistant.windows_security_help(query_lower)
                elif topic == 'forensics':
                    return CyberSecurityAssistant.forensics_help(query_lower)
                elif topic == 'pentesting':
                    return CyberSecurityAssistant.pentesting_help(query_lower)
        
        # General cybersecurity questions
        if any(word in query_lower for word in ['what', 'how', 'why', 'explain', 'tell', 'define']):
            return CyberSecurityAssistant.general_help(query_lower)
        
        # Default comprehensive response
        return {
            'response': "️ AI Cybersecurity Assistant\n\n"
                       "I'm your comprehensive cybersecurity learning companion! I can help you with:\n\n"
                       " Lab Topics:\n"
                       "• SQL Injection attacks\n"
                       "• XSS (Cross-Site Scripting)\n"
                       "• Brute Force attacks\n"
                       "• Privilege Escalation\n\n"
                       " General Topics:\n"
                       "• Network Security\n"
                       "• Cryptography & Encryption\n"
                       "• Malware Analysis\n"
                       "• Web Application Security\n"
                       "• Linux/Windows Security\n"
                       "• Penetration Testing\n"
                       "• Digital Forensics\n\n"
                       " Ask me anything like:\n"
                       "• 'How does SQL injection work?'\n"
                       "• 'Explain network scanning'\n"
                       "• 'What is encryption?'\n"
                       "• 'Give me a hint for this lab'",
            'suggestions': [
                "Give me a hint",
                "Explain SQL injection",
                "How does XSS work?"
            ]
        }
    
    @staticmethod
    def sql_injection_help(query, lab_context):
        """Provide hints for SQL injection, not direct answers"""
        
        # If asking for hints
        if 'hint' in query or 'help' in query or 'stuck' in query:
            return {
                'response': " SQL Injection Hints:\n\n"
                           "Hint 1 - Understanding the Goal:\n"
                           "You need to manipulate the SQL query to bypass authentication.\n\n"
                           "Hint 2 - Think About Logic:\n"
                           "What if you could make the WHERE clause always return true?\n\n"
                           "Hint 3 - Special Characters:\n"
                           "SQL uses single quotes (') to define strings. What happens if you add an extra quote?\n\n"
                           "Hint 4 - Boolean Logic:\n"
                           "The OR operator returns true if either condition is true. Can you create a condition that's always true?\n\n"
                           "Hint 5 - Common Pattern:\n"
                           "Try thinking about: `something' OR 'condition'='condition`\n\n"
                           " Try to figure it out yourself first!",
                'suggestions': [
                    "Explain how SQL queries work",
                    "What does OR do in SQL?",
                    "Give me another hint"
                ]
            }
        
        # If asking how it works (educational)
        elif 'how' in query or 'work' in query or 'explain' in query:
            return {
                'response': " How SQL Injection Works:\n\n"
                           "Step 1 - Normal Query:\n"
                           "```sql\n"
                           "SELECT * FROM users WHERE username='USER' AND password='PASS'\n"
                           "```\n\n"
                           "Step 2 - Vulnerable Input:\n"
                           "If the application doesn't sanitize input, you can break out of the string.\n\n"
                           "Step 3 - Injection:\n"
                           "By adding special characters and SQL keywords, you can change the query logic.\n\n"
                           "Step 4 - Bypass:\n"
                           "Make the WHERE clause always return true, bypassing authentication.\n\n"
                           "Key Concepts:\n"
                           "- Single quotes (') end strings\n"
                           "- OR makes conditions flexible\n"
                           "- Comments (--) ignore the rest\n"
                           "- Always true conditions (1=1)\n\n"
                           " Now try to apply this knowledge!",
                'suggestions': [
                    "Give me a hint",
                    "What are SQL operators?",
                    "How do I test for vulnerabilities?"
                ]
            }
        
        # If asking about concepts
        elif 'what' in query or 'concept' in query:
            return {
                'response': " SQL Injection Concepts:\n\n"
                           "What is it?\n"
                           "A technique to manipulate database queries through user input.\n\n"
                           "Why does it work?\n"
                           "When applications don't properly validate or sanitize user input before using it in SQL queries.\n\n"
                           "Common Targets:\n"
                           "- Login forms\n"
                           "- Search boxes\n"
                           "- URL parameters\n"
                           "- Any field that interacts with a database\n\n"
                           "Key Elements to Understand:\n"
                           "1. String delimiters (quotes)\n"
                           "2. Boolean operators (OR, AND)\n"
                           "3. SQL comments (--)\n"
                           "4. Always-true conditions\n\n"
                           " Use this knowledge to think through the problem!",
                'suggestions': [
                    "Give me a hint",
                    "How does it work?",
                    "What should I try?"
                ]
            }
        
        # If asking about prevention (educational, not cheating)
        elif 'prevent' in query or 'defense' in query or 'protect' in query:
            return {
                'response': "️ SQL Injection Prevention:\n\n"
                           " Prepared Statements - Use parameterized queries\n"
                           " Input Validation - Whitelist allowed characters\n"
                           " Escape Special Characters - Sanitize user input\n"
                           " Least Privilege - Limit database permissions\n"
                           " Web Application Firewall - Filter malicious requests\n\n"
                           "Example Safe Code:\n"
                           "```python\n"
                           "cursor.execute('SELECT * FROM users WHERE username=?', (username,))\n"
                           "```\n\n"
                           "Understanding defenses helps you understand the attack!",
                'suggestions': [
                    "Give me a hint for the lab",
                    "How does it work?",
                    "What should I try?"
                ]
            }
        
        # Default - encourage thinking
        else:
            return {
                'response': " SQL Injection Learning Guide:\n\n"
                           "I'm here to help you learn, not give you the answer!\n\n"
                           "Think about these questions:\n"
                           "1. How are SQL queries structured?\n"
                           "2. What happens when you add a single quote?\n"
                           "3. How can you make a condition always true?\n"
                           "4. What SQL operators do you know?\n\n"
                           "Ask me for:\n"
                           "- 'Give me a hint'\n"
                           "- 'Explain how SQL injection works'\n"
                           "- 'What should I try?'\n\n"
                           " The goal is understanding, not just completing the lab!",
                'suggestions': [
                    "Give me a hint",
                    "Explain how it works",
                    "What should I try?"
                ]
            }
    
    @staticmethod
    def xss_help(query, lab_context):
        """Provide hints for XSS, not direct answers"""
        
        # If asking for hints
        if 'hint' in query or 'help' in query or 'stuck' in query:
            return {
                'response': " XSS (Cross-Site Scripting) Hints:\n\n"
                           "Hint 1 - Understanding XSS:\n"
                           "XSS allows you to inject code that runs in the browser.\n\n"
                           "Hint 2 - HTML Tags:\n"
                           "Browsers execute JavaScript inside certain HTML tags. Which tags can run scripts?\n\n"
                           "Hint 3 - The Script Tag:\n"
                           "The most common way is using `<script>` tags. What goes inside?\n\n"
                           "Hint 4 - Testing:\n"
                           "Try using `alert()` function to test if your script runs.\n\n"
                           "Hint 5 - Basic Structure:\n"
                           "Think: `<tag>javascript_code</tag>`\n\n"
                           " Try to construct the payload yourself!",
                'suggestions': [
                    "Explain how XSS works",
                    "What HTML tags can run scripts?",
                    "Give me another hint"
                ]
            }
        
        # If asking how it works
        elif 'how' in query or 'work' in query or 'explain' in query:
            return {
                'response': " How XSS Works:\n\n"
                           "Step 1 - Injection Point:\n"
                           "Find where user input is displayed on the page.\n\n"
                           "Step 2 - Craft Payload:\n"
                           "Create HTML/JavaScript code that will execute in the browser.\n\n"
                           "Step 3 - Execution:\n"
                           "When the page loads, the browser interprets your input as code.\n\n"
                           "Key Concepts:\n"
                           "- HTML tags can contain JavaScript\n"
                           "- `<script>` tag executes JavaScript\n"
                           "- Event handlers (onerror, onload) can run code\n"
                           "- Browsers execute code they find in HTML\n\n"
                           " Now apply this to create your own payload!",
                'suggestions': [
                    "Give me a hint",
                    "What tags can I use?",
                    "How do I test it?"
                ]
            }
        
        # If asking about concepts
        elif 'what' in query or 'concept' in query:
            return {
                'response': " XSS Concepts:\n\n"
                           "What is XSS?\n"
                           "Cross-Site Scripting allows injecting malicious scripts into web pages.\n\n"
                           "Why does it work?\n"
                           "When applications don't properly encode or sanitize user input before displaying it.\n\n"
                           "Types of XSS:\n"
                           "- Reflected: Script in URL, executed immediately\n"
                           "- Stored: Script saved in database\n"
                           "- DOM-based: Client-side manipulation\n\n"
                           "Key Elements:\n"
                           "1. HTML tags\n"
                           "2. JavaScript code\n"
                           "3. Event handlers\n"
                           "4. Browser execution\n\n"
                           " Use this knowledge to solve the lab!",
                'suggestions': [
                    "Give me a hint",
                    "How does it work?",
                    "What should I try?"
                ]
            }
        
        # If asking about prevention
        elif 'prevent' in query or 'defense' in query:
            return {
                'response': "️ XSS Prevention:\n\n"
                           " Output Encoding - Encode HTML special characters\n"
                           " Input Validation - Whitelist allowed input\n"
                           " Content Security Policy - Restrict script sources\n"
                           " HTTPOnly Cookies - Protect session cookies\n"
                           " Sanitize HTML - Remove dangerous tags\n\n"
                           "Understanding defenses helps you understand the attack!",
                'suggestions': [
                    "Give me a hint for the lab",
                    "How does it work?",
                    "What should I try?"
                ]
            }
        
        # Default
        else:
            return {
                'response': " XSS Learning Guide:\n\n"
                           "I'm here to help you learn, not give you the answer!\n\n"
                           "Think about:\n"
                           "1. How do browsers execute JavaScript?\n"
                           "2. What HTML tags can contain scripts?\n"
                           "3. How can you test if your code runs?\n\n"
                           "Ask me for:\n"
                           "- 'Give me a hint'\n"
                           "- 'Explain how XSS works'\n"
                           "- 'What should I try?'\n\n"
                           " Learn by doing!",
                'suggestions': [
                    "Give me a hint",
                    "Explain how it works",
                    "What should I try?"
                ]
            }
    
    @staticmethod
    def brute_force_help(query, lab_context):
        """Provide hints for brute force, not direct answers"""
        
        # If asking for hints
        if 'hint' in query or 'help' in query or 'stuck' in query:
            return {
                'response': " Brute Force Hints:\n\n"
                           "Hint 1 - Understanding Brute Force:\n"
                           "Try common passwords systematically until one works.\n\n"
                           "Hint 2 - Common Patterns:\n"
                           "People often use simple, predictable passwords.\n\n"
                           "Hint 3 - Think Simple:\n"
                           "What's the most common password for 'admin' accounts?\n\n"
                           "Hint 4 - Variations:\n"
                           "Try combinations of 'admin', 'password', and numbers like '123'.\n\n"
                           "Hint 5 - Start Basic:\n"
                           "The simplest passwords are often: username + common number\n\n"
                           " Try different combinations yourself!",
                'suggestions': [
                    "Explain how brute force works",
                    "What makes a password weak?",
                    "Give me another hint"
                ]
            }
        
        # If asking how it works
        elif 'how' in query or 'work' in query or 'explain' in query:
            return {
                'response': " How Brute Force Works:\n\n"
                           "Step 1 - Target:\n"
                           "Identify the login form or authentication system.\n\n"
                           "Step 2 - Password List:\n"
                           "Create or use a list of common passwords.\n\n"
                           "Step 3 - Systematic Testing:\n"
                           "Try each password until you find the right one.\n\n"
                           "Step 4 - Success:\n"
                           "When a password works, you gain access.\n\n"
                           "Key Concepts:\n"
                           "- Common password patterns\n"
                           "- Dictionary attacks\n"
                           "- Weak password choices\n"
                           "- Trial and error\n\n"
                           " Now try to crack the password!",
                'suggestions': [
                    "Give me a hint",
                    "What are common passwords?",
                    "What should I try first?"
                ]
            }
        
        # If asking about concepts
        elif 'what' in query or 'concept' in query:
            return {
                'response': " Brute Force Concepts:\n\n"
                           "What is it?\n"
                           "Systematically trying passwords until finding the correct one.\n\n"
                           "Why does it work?\n"
                           "Many people use weak, predictable passwords.\n\n"
                           "Common Weak Passwords:\n"
                           "- Simple words (password, admin)\n"
                           "- Sequential numbers (123456)\n"
                           "- Username variations\n"
                           "- Common combinations\n\n"
                           "Attack Types:\n"
                           "- Dictionary attack\n"
                           "- Credential stuffing\n"
                           "- Hybrid attacks\n\n"
                           " Use this knowledge to think through the problem!",
                'suggestions': [
                    "Give me a hint",
                    "How does it work?",
                    "What should I try?"
                ]
            }
        
        # If asking about prevention
        elif 'prevent' in query or 'defense' in query:
            return {
                'response': "️ Brute Force Prevention:\n\n"
                           " Account Lockout - Lock after failed attempts\n"
                           " Rate Limiting - Slow down attempts\n"
                           " CAPTCHA - Prevent automation\n"
                           " Strong Passwords - Require complexity\n"
                           " MFA - Multi-factor authentication\n\n"
                           "Understanding defenses helps you understand the attack!",
                'suggestions': [
                    "Give me a hint for the lab",
                    "How does it work?",
                    "What should I try?"
                ]
            }
        
        # Default
        else:
            return {
                'response': " Brute Force Learning Guide:\n\n"
                           "I'm here to help you learn, not give you the answer!\n\n"
                           "Think about:\n"
                           "1. What passwords do people commonly use?\n"
                           "2. What's predictable about weak passwords?\n"
                           "3. How would you guess someone's password?\n\n"
                           "Ask me for:\n"
                           "- 'Give me a hint'\n"
                           "- 'Explain how brute force works'\n"
                           "- 'What should I try?'\n\n"
                           " Think like an attacker!",
                'suggestions': [
                    "Give me a hint",
                    "Explain how it works",
                    "What should I try?"
                ]
            }
    
    @staticmethod
    def privilege_escalation_help(query, lab_context):
        """Provide hints for privilege escalation, not direct answers"""
        
        # If asking for hints
        if 'hint' in query or 'help' in query or 'stuck' in query:
            return {
                'response': " Privilege Escalation Hints:\n\n"
                           "Hint 1 - Understanding the Goal:\n"
                           "You need to gain higher privileges (like admin or root).\n\n"
                           "Hint 2 - Linux Commands:\n"
                           "In Linux, what command lets you run things as another user?\n\n"
                           "Hint 3 - The 'sudo' Command:\n"
                           "This command runs programs with elevated privileges.\n\n"
                           "Hint 4 - Switching Users:\n"
                           "Think about commands that switch to the root user.\n\n"
                           "Hint 5 - Common Pattern:\n"
                           "Try: `sudo` + command to become superuser\n\n"
                           " Try to figure out the command!",
                'suggestions': [
                    "Explain how privilege escalation works",
                    "What is sudo?",
                    "Give me another hint"
                ]
            }
        
        # If asking how it works
        elif 'how' in query or 'work' in query or 'explain' in query:
            return {
                'response': " How Privilege Escalation Works:\n\n"
                           "Step 1 - Initial Access:\n"
                           "Start with low-privilege user access.\n\n"
                           "Step 2 - Find Weakness:\n"
                           "Look for misconfigurations or vulnerabilities.\n\n"
                           "Step 3 - Exploit:\n"
                           "Use commands or techniques to gain higher privileges.\n\n"
                           "Step 4 - Elevated Access:\n"
                           "Now you have admin/root privileges.\n\n"
                           "Key Concepts:\n"
                           "- User privilege levels\n"
                           "- Sudo command\n"
                           "- Root/administrator access\n"
                           "- Permission systems\n\n"
                           " Now try to escalate your privileges!",
                'suggestions': [
                    "Give me a hint",
                    "What commands can I use?",
                    "What should I try?"
                ]
            }
        
        # If asking about concepts
        elif 'what' in query or 'concept' in query:
            return {
                'response': " Privilege Escalation Concepts:\n\n"
                           "What is it?\n"
                           "Gaining higher access levels than initially granted.\n\n"
                           "Why does it work?\n"
                           "Misconfigurations, weak permissions, or vulnerabilities.\n\n"
                           "Types:\n"
                           "- Vertical: User → Admin/Root\n"
                           "- Horizontal: User A → User B\n\n"
                           "Common Methods:\n"
                           "- Sudo misconfigurations\n"
                           "- SUID binaries\n"
                           "- Kernel exploits\n"
                           "- Weak file permissions\n\n"
                           " Use this knowledge to solve the lab!",
                'suggestions': [
                    "Give me a hint",
                    "How does it work?",
                    "What should I try?"
                ]
            }
        
        # If asking about prevention
        elif 'prevent' in query or 'defense' in query:
            return {
                'response': "️ Privilege Escalation Prevention:\n\n"
                           " Least Privilege - Minimal necessary permissions\n"
                           " Regular Updates - Patch vulnerabilities\n"
                           " Proper Permissions - Secure file permissions\n"
                           " Sudo Configuration - Restrict sudo access\n"
                           " Monitoring - Detect privilege changes\n\n"
                           "Understanding defenses helps you understand the attack!",
                'suggestions': [
                    "Give me a hint for the lab",
                    "How does it work?",
                    "What should I try?"
                ]
            }
        
        # Default
        else:
            return {
                'response': " Privilege Escalation Learning Guide:\n\n"
                           "I'm here to help you learn, not give you the answer!\n\n"
                           "Think about:\n"
                           "1. What commands give you elevated privileges?\n"
                           "2. How do you become root/admin?\n"
                           "3. What does 'sudo' do?\n\n"
                           "Ask me for:\n"
                           "- 'Give me a hint'\n"
                           "- 'Explain how privilege escalation works'\n"
                           "- 'What should I try?'\n\n"
                           " Learn by exploring!",
                'suggestions': [
                    "Give me a hint",
                    "Explain how it works",
                    "What should I try?"
                ]
            }
    
    @staticmethod
    def general_help(query):
        """General cybersecurity help - direct and helpful"""
        # Provide direct, helpful responses based on what they're asking
        if 'what is' in query or 'define' in query or 'explain' in query:
            return {
                'response': " I can help you understand cybersecurity concepts!\n\n"
                           "I have knowledge about:\n\n"
                           " Attack Techniques - SQL Injection, XSS, Brute Force, etc.\n"
                           " Network Security - Scanning, protocols, firewalls\n"
                           " Cryptography - Encryption, hashing, SSL/TLS\n"
                           " Malware - Viruses, trojans, ransomware\n"
                           " Web Security - OWASP Top 10, secure coding\n"
                           " System Security - Linux, Windows hardening\n"
                           " Forensics - Investigation and analysis\n"
                           " Penetration Testing - Tools and methodologies\n\n"
                           "Ask me anything specific!",
                'suggestions': [
                    "Explain SQL injection",
                    "What is encryption?",
                    "How does XSS work?"
                ]
            }
        else:
            # For general queries, be helpful and direct
            return {
                'response': "️ Cybersecurity Assistant\n\n"
                           "I'm here to help you learn cybersecurity! Ask me about:\n\n"
                           "• Lab Help - Get hints for SQL injection, XSS, brute force, privilege escalation\n"
                           "• Concepts - Understand how attacks work\n"
                           "• Tools - Learn about security tools and techniques\n"
                           "• Defense - How to protect against attacks\n\n"
                           "What would you like to know?",
                'suggestions': [
                    "Give me a hint for SQL injection",
                    "Explain network security",
                    "What is malware?"
                ]
            }
    
    @staticmethod
    def network_security_help(query):
        """Network security and scanning help"""
        return {
            'response': " Network Security\n\n"
                       "Key Concepts:\n"
                       "• Port Scanning - Identifying open ports on target systems\n"
                       "• Network Protocols - TCP, UDP, ICMP, HTTP, HTTPS\n"
                       "• Firewalls - Network traffic filtering and protection\n"
                       "• IDS/IPS - Intrusion Detection/Prevention Systems\n\n"
                       "Common Tools:\n"
                       "• Nmap - Network scanner\n"
                       "• Wireshark - Packet analyzer\n"
                       "• Netcat - Network utility\n\n"
                       "Attack Vectors:\n"
                       "• Man-in-the-Middle (MITM)\n"
                       "• DDoS attacks\n"
                       "• ARP spoofing\n"
                       "• DNS poisoning",
            'suggestions': [
                "Explain port scanning",
                "What is a firewall?",
                "How does MITM work?"
            ]
        }
    
    @staticmethod
    def cryptography_help(query):
        """Cryptography and encryption help"""
        return {
            'response': " Cryptography & Encryption\n\n"
                       "Encryption Types:\n"
                       "• Symmetric - Same key for encryption/decryption (AES, DES)\n"
                       "• Asymmetric - Public/private key pairs (RSA, ECC)\n\n"
                       "Hashing:\n"
                       "• MD5 - Weak, deprecated\n"
                       "• SHA-1 - Weak, avoid\n"
                       "• SHA-256 - Strong, recommended\n"
                       "• bcrypt - Password hashing\n\n"
                       "SSL/TLS:\n"
                       "• Secure communication protocols\n"
                       "• Certificate-based authentication\n"
                       "• HTTPS implementation\n\n"
                       "Common Attacks:\n"
                       "• Brute force on weak encryption\n"
                       "• Rainbow table attacks\n"
                       "• Man-in-the-Middle on weak SSL",
            'suggestions': [
                "Explain hashing vs encryption",
                "What is RSA?",
                "How does SSL work?"
            ]
        }
    
    @staticmethod
    def malware_help(query):
        """Malware analysis help"""
        return {
            'response': " Malware & Threats\n\n"
                       "Malware Types:\n"
                       "• Virus - Self-replicating code\n"
                       "• Worm - Self-propagating malware\n"
                       "• Trojan - Disguised malicious software\n"
                       "• Ransomware - Encrypts files for ransom\n"
                       "• Spyware - Steals information\n"
                       "• Rootkit - Hides malicious activity\n\n"
                       "Analysis Techniques:\n"
                       "• Static analysis - Examining code without execution\n"
                       "• Dynamic analysis - Running in sandbox\n"
                       "• Behavioral analysis - Monitoring actions\n\n"
                       "Protection:\n"
                       "• Antivirus software\n"
                       "• Sandboxing\n"
                       "• Regular updates\n"
                       "• User awareness",
            'suggestions': [
                "Explain ransomware",
                "What is a rootkit?",
                "How to analyze malware?"
            ]
        }
    
    @staticmethod
    def phishing_help(query):
        """Phishing and social engineering help"""
        return {
            'response': " Phishing & Social Engineering\n\n"
                       "Phishing Types:\n"
                       "• Email Phishing - Fake emails\n"
                       "• Spear Phishing - Targeted attacks\n"
                       "• Whaling - Targeting executives\n"
                       "• Smishing - SMS phishing\n"
                       "• Vishing - Voice/phone phishing\n\n"
                       "Red Flags:\n"
                       "• Urgent language\n"
                       "• Suspicious sender\n"
                       "• Generic greetings\n"
                       "• Spelling errors\n"
                       "• Suspicious links\n\n"
                       "Social Engineering:\n"
                       "• Pretexting - Creating false scenarios\n"
                       "• Baiting - Offering something enticing\n"
                       "• Tailgating - Physical access\n\n"
                       "Prevention:\n"
                       "• Verify sender identity\n"
                       "• Don't click suspicious links\n"
                       "• Enable 2FA\n"
                       "• Security awareness training",
            'suggestions': [
                "How to spot phishing?",
                "What is spear phishing?",
                "Social engineering techniques"
            ]
        }
    
    @staticmethod
    def firewall_help(query):
        """Firewall and filtering help"""
        return {
            'response': "️ Firewalls & Network Filtering\n\n"
                       "Firewall Types:\n"
                       "• Packet Filtering - Inspects packets\n"
                       "• Stateful Inspection - Tracks connections\n"
                       "• Application Layer - Deep packet inspection\n"
                       "• Next-Gen Firewalls - Advanced features\n\n"
                       "Common Tools:\n"
                       "• iptables (Linux)\n"
                       "• Windows Firewall\n"
                       "• pfSense\n"
                       "• Cisco ASA\n\n"
                       "Rules:\n"
                       "• Allow/Deny traffic\n"
                       "• Port-based filtering\n"
                       "• IP-based filtering\n"
                       "• Protocol filtering\n\n"
                       "Best Practices:\n"
                       "• Default deny policy\n"
                       "• Least privilege\n"
                       "• Regular rule audits\n"
                       "• Logging and monitoring",
            'suggestions': [
                "Explain iptables",
                "How to configure firewall?",
                "What is stateful inspection?"
            ]
        }
    
    @staticmethod
    def web_security_help(query):
        """Web application security help"""
        return {
            'response': " Web Application Security\n\n"
                       "OWASP Top 10:\n"
                       "1. Injection (SQL, XSS, etc.)\n"
                       "2. Broken Authentication\n"
                       "3. Sensitive Data Exposure\n"
                       "4. XML External Entities (XXE)\n"
                       "5. Broken Access Control\n"
                       "6. Security Misconfiguration\n"
                       "7. Cross-Site Scripting (XSS)\n"
                       "8. Insecure Deserialization\n"
                       "9. Using Components with Known Vulnerabilities\n"
                       "10. Insufficient Logging & Monitoring\n\n"
                       "Security Headers:\n"
                       "• Content-Security-Policy\n"
                       "• X-Frame-Options\n"
                       "• X-XSS-Protection\n"
                       "• Strict-Transport-Security\n\n"
                       "Best Practices:\n"
                       "• Input validation\n"
                       "• Output encoding\n"
                       "• Secure session management\n"
                       "• HTTPS everywhere",
            'suggestions': [
                "Explain OWASP Top 10",
                "What are security headers?",
                "How to secure web apps?"
            ]
        }
    
    @staticmethod
    def linux_security_help(query):
        """Linux security help"""
        return {
            'response': " Linux Security\n\n"
                       "User Management:\n"
                       "• sudo - Execute as superuser\n"
                       "• su - Switch user\n"
                       "• chmod - Change permissions\n"
                       "• chown - Change ownership\n\n"
                       "File Permissions:\n"
                       "• Read (r) - 4\n"
                       "• Write (w) - 2\n"
                       "• Execute (x) - 1\n"
                       "• Example: chmod 755 file\n\n"
                       "Security Tools:\n"
                       "• SELinux - Security-Enhanced Linux\n"
                       "• AppArmor - Application security\n"
                       "• fail2ban - Intrusion prevention\n"
                       "• rkhunter - Rootkit detection\n\n"
                       "Hardening:\n"
                       "• Disable root login\n"
                       "• Use SSH keys\n"
                       "• Keep system updated\n"
                       "• Minimal services\n"
                       "• Firewall configuration",
            'suggestions': [
                "Explain Linux permissions",
                "What is sudo?",
                "How to harden Linux?"
            ]
        }
    
    @staticmethod
    def windows_security_help(query):
        """Windows security help"""
        return {
            'response': " Windows Security\n\n"
                       "Security Features:\n"
                       "• Windows Defender\n"
                       "• BitLocker encryption\n"
                       "• Windows Firewall\n"
                       "• UAC (User Account Control)\n\n"
                       "PowerShell Security:\n"
                       "• Execution policies\n"
                       "• Script signing\n"
                       "• Constrained language mode\n\n"
                       "Active Directory:\n"
                       "• Group Policy Objects (GPO)\n"
                       "• Domain security\n"
                       "• Kerberos authentication\n\n"
                       "Common Attacks:\n"
                       "• Pass-the-Hash\n"
                       "• Mimikatz credential theft\n"
                       "• DLL injection\n"
                       "• Registry manipulation\n\n"
                       "Hardening:\n"
                       "• Disable unnecessary services\n"
                       "• Apply security patches\n"
                       "• Use strong passwords\n"
                       "• Enable logging",
            'suggestions': [
                "Explain UAC",
                "What is PowerShell?",
                "How to secure Windows?"
            ]
        }
    
    @staticmethod
    def forensics_help(query):
        """Digital forensics help"""
        return {
            'response': " Digital Forensics\n\n"
                       "Investigation Process:\n"
                       "1. Identification - Recognize evidence\n"
                       "2. Preservation - Protect from tampering\n"
                       "3. Collection - Gather evidence\n"
                       "4. Analysis - Examine data\n"
                       "5. Reporting - Document findings\n\n"
                       "Tools:\n"
                       "• Autopsy - Digital forensics platform\n"
                       "• FTK - Forensic Toolkit\n"
                       "• EnCase - Investigation software\n"
                       "• Volatility - Memory forensics\n\n"
                       "Evidence Types:\n"
                       "• Disk images\n"
                       "• Memory dumps\n"
                       "• Network traffic\n"
                       "• Log files\n\n"
                       "Best Practices:\n"
                       "• Chain of custody\n"
                       "• Write blockers\n"
                       "• Hash verification\n"
                       "• Detailed documentation",
            'suggestions': [
                "Explain chain of custody",
                "What is memory forensics?",
                "How to collect evidence?"
            ]
        }
    
    @staticmethod
    def pentesting_help(query):
        """Penetration testing help"""
        return {
            'response': " Penetration Testing\n\n"
                       "Testing Phases:\n"
                       "1. Reconnaissance - Information gathering\n"
                       "2. Scanning - Identify vulnerabilities\n"
                       "3. Exploitation - Gain access\n"
                       "4. Post-Exploitation - Maintain access\n"
                       "5. Reporting - Document findings\n\n"
                       "Common Tools:\n"
                       "• Metasploit - Exploitation framework\n"
                       "• Burp Suite - Web app testing\n"
                       "• Nmap - Network scanning\n"
                       "• Wireshark - Packet analysis\n"
                       "• John the Ripper - Password cracking\n\n"
                       "Testing Types:\n"
                       "• Black Box - No prior knowledge\n"
                       "• White Box - Full knowledge\n"
                       "• Gray Box - Partial knowledge\n\n"
                       "Methodologies:\n"
                       "• OWASP Testing Guide\n"
                       "• PTES (Penetration Testing Execution Standard)\n"
                       "• OSSTMM (Open Source Security Testing Methodology)",
            'suggestions': [
                "Explain Metasploit",
                "What is reconnaissance?",
                "How to do pentesting?"
            ]
        }

# Attack detection functions
def detect_sql_injection(input_data):
    """Simulate SQL injection detection"""
    if not input_data:
        return False
    upper = input_data.upper()
    return ("' OR '1'='1" in input_data or 
            "' OR 1=1" in upper or
            ("'" in input_data and "OR" in upper and "=" in input_data))

def detect_xss(input_data):
    """Simulate XSS detection"""
    if not input_data:
        return False
    lower = input_data.lower()
    return ("<script>" in lower or 
            "javascript:" in lower or
            ("<" in input_data and "alert" in lower))

def detect_brute_force(input_data):
    """Simulate brute force detection - checks against user-defined passwords"""
    if not input_data:
        return False
    
    # Get user-defined passwords from database
    user_id = session.get('user_id')
    if not user_id:
        return False
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if user has set custom passwords for brute force lab
    cursor.execute('SELECT config_value FROM lab_configs WHERE user_id = ? AND lab_type = ? AND config_key = ?',
                  (user_id, 'brute_force', 'target_passwords'))
    config = cursor.fetchone()
    conn.close()
    
    if config and config['config_value']:
        # Use user-defined passwords (stored as comma-separated)
        target_passwords = [p.strip().lower() for p in config['config_value'].split(',')]
        return input_data.lower() in target_passwords
    else:
        # Default passwords if user hasn't set any
        common_passwords = ["admin", "password", "123456", "admin123"]
        return input_data.lower() in common_passwords

def detect_privilege_escalation(input_data):
    """Simulate privilege escalation detection"""
    if not input_data:
        return False
    upper = input_data.upper()
    return ("SUDO" in upper or 
            "SU -" in upper or
            "CHMOD 777" in upper or
            "ADMIN" in upper)

# PDF Certificate Generation
def generate_certificate_pdf(certificate_data, username):
    """Generate PDF certificate"""
    if not REPORTLAB_AVAILABLE:
        return None
    
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Background and border
    c.setFillColor(colors.HexColor('#0f172a'))
    c.rect(0, 0, width, height, fill=True)
    
    # Border
    c.setStrokeColor(colors.HexColor('#00f0ff'))
    c.setLineWidth(3)
    c.rect(40, 40, width-80, height-80, fill=False)
    
    # Decorative corners
    corner_size = 30
    c.line(50, height-50, 50+corner_size, height-50)
    c.line(50, height-50, 50, height-50-corner_size)
    c.line(width-50, height-50, width-50-corner_size, height-50)
    c.line(width-50, height-50, width-50, height-50-corner_size)
    c.line(50, 50, 50+corner_size, 50)
    c.line(50, 50, 50, 50+corner_size)
    c.line(width-50, 50, width-50-corner_size, 50)
    c.line(width-50, 50, width-50, 50+corner_size)
    
    # Title
    c.setFillColor(colors.HexColor('#00f0ff'))
    c.setFont("Helvetica-Bold", 36)
    c.drawCentredString(width/2, height-120, "CERTIFICATE OF COMPLETION")
    
    # Subtitle
    c.setFillColor(colors.HexColor('#94a3b8'))
    c.setFont("Helvetica", 14)
    c.drawCentredString(width/2, height-150, "AI Cyber Range - Intelligent Cybersecurity Training Platform")
    
    # Recipient
    c.setFont("Helvetica", 12)
    c.drawCentredString(width/2, height-200, "This is to certify that")
    
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 32)
    c.drawCentredString(width/2, height-240, username.upper())
    
    # Achievement text
    c.setFillColor(colors.HexColor('#94a3b8'))
    c.setFont("Helvetica", 11)
    achievement_text = "has successfully completed the comprehensive cybersecurity training program,"
    c.drawCentredString(width/2, height-280, achievement_text)
    achievement_text2 = "demonstrating proficiency in identifying and exploiting security vulnerabilities"
    c.drawCentredString(width/2, height-300, achievement_text2)
    achievement_text3 = "across multiple difficulty levels."
    c.drawCentredString(width/2, height-320, achievement_text3)
    
    # Skills box
    c.setStrokeColor(colors.HexColor('#00f0ff'))
    c.setLineWidth(1)
    c.rect(100, height-420, width-200, 60, fill=False)
    
    c.setFillColor(colors.HexColor('#00f0ff'))
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(width/2, height-375, "Skills Mastered:")
    
    c.setFillColor(colors.HexColor('#94a3b8'))
    c.setFont("Helvetica", 10)
    c.drawCentredString(width/2, height-395, certificate_data['skills_mastered'])
    
    # Grade
    c.setFont("Helvetica", 11)
    c.drawCentredString(width/2, height-450, "Final Grade")
    
    c.setFillColor(colors.HexColor('#10b981'))
    c.setFont("Helvetica-Bold", 40)
    c.drawCentredString(width/2, height-495, f"{certificate_data['final_grade']:.1f}%")
    
    # Certificate details
    c.setFillColor(colors.HexColor('#94a3b8'))
    c.setFont("Helvetica", 10)
    c.drawString(150, 180, "Certificate Number:")
    c.setFillColor(colors.HexColor('#00f0ff'))
    c.setFont("Courier-Bold", 11)
    c.drawString(150, 165, certificate_data['certificate_number'])
    
    c.setFillColor(colors.HexColor('#94a3b8'))
    c.setFont("Helvetica", 10)
    c.drawString(width-250, 180, "Issue Date:")
    c.setFillColor(colors.HexColor('#00f0ff'))
    c.setFont("Helvetica-Bold", 11)
    if isinstance(certificate_data['issue_date'], str):
        issue_date = certificate_data['issue_date']
    else:
        issue_date = certificate_data['issue_date'].strftime('%B %d, %Y')
    c.drawString(width-250, 165, issue_date)
    
    # Signature line
    c.setStrokeColor(colors.HexColor('#00f0ff'))
    c.setLineWidth(2)
    c.line(width/2-100, 120, width/2+100, 120)
    
    c.setFillColor(colors.HexColor('#94a3b8'))
    c.setFont("Helvetica", 9)
    c.drawCentredString(width/2, 105, "AI Cyber Range Platform")
    c.drawCentredString(width/2, 92, "Authorized Signature")
    
    c.save()
    buffer.seek(0)
    return buffer

@app.route('/ai-assistant', methods=['POST'])
def ai_assistant():
    """AI Assistant endpoint"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.get_json()
    user_query = data.get('query', '')
    lab_context = data.get('lab_context', None)
    
    if not user_query:
        return jsonify({'error': 'No query provided'}), 400
    
    response = CyberSecurityAssistant.get_response(user_query, lab_context)
    return jsonify(response)

@app.route('/ai-assistant-page')
def ai_assistant_page():
    """AI Assistant chat page"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('ai_assistant.html')

# Routes
@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirmPassword')
        
        # Validation
        if not all([username, email, password, confirm_password]):
            flash('All fields are required', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters', 'error')
            return render_template('register.html')
        
        # Prevent registration with admin username
        if username.lower() == 'admin':
            flash('This username is reserved', 'error')
            return render_template('register.html')
        
        # Create user (always as student)
        conn = None
        try:
            conn = get_db()
            cursor = conn.cursor()
            password_hash = generate_password_hash(password)
            cursor.execute('INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)',
                          (username, email, password_hash, 'student'))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists', 'error')
            return render_template('register.html')
        finally:
            if conn:
                conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not all([username, password]):
            flash('Username and password are required', 'error')
            return render_template('login.html')
        
        # Hardcoded admin credentials
        if username == 'Admin' and password == 'Krisha':
            # Create admin session
            session['user_id'] = 0  # Special ID for hardcoded admin
            session['username'] = 'Admin'
            session['role'] = 'admin'
            return redirect(url_for('admin_dashboard'))
        
        # Regular user login
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? AND is_active = 1', (username,))
        user = cursor.fetchone()
        
        if user and check_password_hash(user['password_hash'], password):
            # Update last login
            cursor.execute('UPDATE users SET last_login = ? WHERE user_id = ?',
                          (datetime.now(), user['user_id']))
            conn.commit()
            conn.close()
            
            # Create session
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['role'] = user['role']
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
            conn.close()
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    """Comprehensive dashboard with progress, assessment, and activity reports"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    # Get labs
    cursor.execute('SELECT * FROM labs ORDER BY lab_id')
    labs = cursor.fetchall()
    
    # Get user certificates
    cursor.execute('SELECT * FROM certificates WHERE user_id = ? ORDER BY issue_date DESC', (user_id,))
    certificates = cursor.fetchall()
    
    # Get assessment/progress data
    cursor.execute('SELECT * FROM assessments WHERE user_id = ?', (user_id,))
    assessment = cursor.fetchone()
    
    # If no assessment exists, create one
    if not assessment:
        assessment_data = AssessmentEngine.evaluate_student(user_id)
        # Re-fetch the assessment from database
        cursor.execute('SELECT * FROM assessments WHERE user_id = ?', (user_id,))
        assessment = cursor.fetchone()
    
    progress = {
        'overall_grade': assessment['overall_grade'] if assessment else 0,
        'labs_completed': assessment['total_labs_completed'] if assessment else 0,
        'beginner_score': assessment['beginner_score'] if assessment else 0,
        'intermediate_score': assessment['intermediate_score'] if assessment else 0,
        'advanced_score': assessment['advanced_score'] if assessment else 0,
        'beginner_completed': assessment['beginner_completed'] if assessment else False,
        'intermediate_completed': assessment['intermediate_completed'] if assessment else False,
        'advanced_completed': assessment['advanced_completed'] if assessment else False,
        'certificate_eligible': assessment['certificate_eligible'] if assessment else False,
        'ai_evaluation': assessment['ai_evaluation'] if assessment else '',
        'strengths': assessment['strengths'] if assessment else '',
        'weaknesses': assessment['weaknesses'] if assessment else '',
        'recommendations': assessment['recommendations'] if assessment else ''
    }
    
    # Get recent scores
    cursor.execute('''SELECT s.*, l.lab_name FROM scores s
                     JOIN labs l ON s.lab_id = l.lab_id
                     WHERE s.user_id = ?
                     ORDER BY s.last_attempt DESC LIMIT 5''', (user_id,))
    recent_scores = cursor.fetchall()
    
    # Get activity logs (reports data)
    cursor.execute('''SELECT l.*, labs.lab_name FROM logs l
                     JOIN labs ON l.lab_id = labs.lab_id
                     WHERE l.user_id = ?
                     ORDER BY l.timestamp DESC LIMIT 10''', (user_id,))
    activity_logs = cursor.fetchall()
    
    conn.close()
    
    return render_template('dashboard.html', 
                          labs=labs, 
                          certificates=certificates,
                          progress=progress,
                          assessment=assessment,
                          recent_scores=recent_scores,
                          activity_logs=activity_logs)

@app.route('/labs')
def labs_page():
    """Labs listing page"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM labs')
    labs = cursor.fetchall()
    
    # Get progress for each lab
    user_id = session['user_id']
    cursor.execute('SELECT * FROM scores WHERE user_id = ?', (user_id,))
    scores = cursor.fetchall()
    
    lab_progress = {}
    for score in scores:
        lab_progress[score['lab_id']] = score
    
    conn.close()
    return render_template('labs_page.html', labs=labs, lab_progress=lab_progress)

@app.route('/lab/config', methods=['POST'])
def save_lab_config():
    """Save lab configuration (e.g., passwords for brute force lab)"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    user_id = session['user_id']
    lab_type = request.form.get('lab_type')
    config_key = request.form.get('config_key')
    config_value = request.form.get('config_value')
    
    if not all([lab_type, config_key, config_value]):
        return jsonify({'success': False, 'message': 'Missing required fields'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''INSERT OR REPLACE INTO lab_configs (user_id, lab_type, config_key, config_value)
                         VALUES (?, ?, ?, ?)''',
                      (user_id, lab_type, config_key, config_value))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Configuration saved successfully'})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/lab/config/<lab_type>/<config_key>', methods=['GET'])
def get_lab_config(lab_type, config_key):
    """Get lab configuration"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT config_value FROM lab_configs WHERE user_id = ? AND lab_type = ? AND config_key = ?',
                  (user_id, lab_type, config_key))
    config = cursor.fetchone()
    conn.close()
    
    if config:
        return jsonify({'success': True, 'value': config['config_value']})
    else:
        return jsonify({'success': False, 'message': 'Configuration not found'}), 404

@app.route('/lab/<lab_type>', methods=['GET', 'POST'])
def lab(lab_type):
    """Lab page"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM labs WHERE lab_type = ?', (lab_type,))
    lab_info = cursor.fetchone()
    
    if not lab_info:
        conn.close()
        flash('Lab not found', 'error')
        return redirect(url_for('dashboard'))
    
    result_data = None
    
    if request.method == 'POST':
        user_input = request.form.get('userInput', '')
        user_id = session['user_id']
        lab_id = lab_info['lab_id']
        
        # Detect attack
        is_successful = False
        if lab_type == 'sql_injection':
            is_successful = detect_sql_injection(user_input)
        elif lab_type == 'xss':
            is_successful = detect_xss(user_input)
        elif lab_type == 'brute_force':
            is_successful = detect_brute_force(user_input)
        elif lab_type == 'privilege_escalation':
            is_successful = detect_privilege_escalation(user_input)
        
        result = 'success' if is_successful else 'failed'
        
        # Log activity
        ip_address = request.remote_addr
        cursor.execute('''INSERT INTO logs (user_id, lab_id, action_type, input_data, result, risk_level, ip_address)
                         VALUES (?, ?, ?, ?, ?, ?, ?)''',
                      (user_id, lab_id, f'{lab_info["lab_name"]} Attempt', user_input, result, 'medium', ip_address))
        conn.commit()
        
        # Get attempt counts
        cursor.execute('SELECT COUNT(*) as count FROM logs WHERE user_id = ? AND lab_id = ?', (user_id, lab_id))
        total_attempts = cursor.fetchone()['count']
        
        cursor.execute('SELECT * FROM scores WHERE user_id = ? AND lab_id = ?', (user_id, lab_id))
        score_record = cursor.fetchone()
        successful_attempts = score_record['successful_attempts'] if score_record else 0
        
        if is_successful:
            successful_attempts += 1
        
        # AI Analysis
        analysis = AIAnalyzer.analyze_performance(user_id, lab_id, user_input, is_successful, 
                                                  total_attempts, successful_attempts)
        
        # Update scores
        cursor.execute('''INSERT OR REPLACE INTO scores 
                         (user_id, lab_id, attempts, successful_attempts, risk_score, performance_score, feedback)
                         VALUES (?, ?, ?, ?, ?, ?, ?)''',
                      (user_id, lab_id, total_attempts, successful_attempts, 
                       analysis['risk_score'], analysis['performance_score'], analysis['feedback']))
        conn.commit()
        
        # Update assessment after each lab completion
        AssessmentEngine.evaluate_student(user_id)
        
        result_data = {
            'result': result,
            'is_successful': is_successful,
            'feedback': analysis['feedback'],
            'risk_score': analysis['risk_score'],
            'performance_score': analysis['performance_score'],
            'attempts': total_attempts
        }
    
    conn.close()
    return render_template(f'labs/{lab_type}.html', lab=lab_info, result=result_data)

@app.route('/reports')
def reports():
    """Redirect to dashboard (reports now integrated)"""
    return redirect(url_for('dashboard'))

@app.route('/assessment')
def assessment():
    """Redirect to dashboard (assessment now integrated)"""
    return redirect(url_for('dashboard'))
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    # Get AI evaluation
    evaluation = AssessmentEngine.evaluate_student(user_id)
    
    # Get existing certificate if any
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM certificates WHERE user_id = ?', (user_id,))
    certificate = cursor.fetchone()
    conn.close()
    
    return render_template('assessment.html', 
                          evaluation=evaluation, 
                          certificate=certificate)

@app.route('/certificate')
def certificate():
    """Generate and display certificate"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    # Check if certificate already exists
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM certificates WHERE user_id = ?', (user_id,))
    existing_cert = cursor.fetchone()
    
    if existing_cert:
        # Get user info
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()
        
        return render_template('certificate.html', 
                             certificate=existing_cert,
                             username=user['username'])
    
    conn.close()
    
    # Try to generate new certificate
    result = AssessmentEngine.generate_certificate(user_id)
    
    if result['success']:
        return render_template('certificate.html', 
                             certificate={
                                 'certificate_number': result['certificate_number'],
                                 'issue_date': result['issue_date'],
                                 'final_grade': result['final_grade'],
                                 'skills_mastered': result['skills_mastered']
                             },
                             username=result['username'])
    else:
        flash(result['message'], 'error')
        return redirect(url_for('assessment'))

@app.route('/certificate/download/<certificate_number>')
def download_certificate(certificate_number):
    """Download certificate as PDF"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if not REPORTLAB_AVAILABLE:
        flash('PDF generation not available. Please install reportlab: pip install reportlab', 'error')
        return redirect(url_for('certificate'))
    
    user_id = session['user_id']
    
    # Get certificate
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT c.*, u.username FROM certificates c JOIN users u ON c.user_id = u.user_id WHERE c.certificate_number = ? AND c.user_id = ?', 
                  (certificate_number, user_id))
    cert = cursor.fetchone()
    conn.close()
    
    if not cert:
        flash('Certificate not found', 'error')
        return redirect(url_for('dashboard'))
    
    # Generate PDF
    pdf_buffer = generate_certificate_pdf(cert, cert['username'])
    
    if pdf_buffer:
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Certificate_{certificate_number}.pdf'
        )
    else:
        flash('Error generating PDF', 'error')
        return redirect(url_for('certificate'))

@app.route('/resources')
def resources():
    """Resources page with videos"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM resources ORDER BY created_at DESC')
    all_resources = cursor.fetchall()
    conn.close()
    
    return render_template('resources.html', resources=all_resources)

@app.route('/resources/add', methods=['POST'])
def add_resource():
    """Add new video resource (YouTube URL or file upload)"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    title = request.form.get('title')
    video_url = request.form.get('video_url', '')
    description = request.form.get('description', '')
    category = request.form.get('category', 'general')
    
    # Check if it's a file upload or YouTube URL
    if 'video_file' in request.files and request.files['video_file'].filename:
        # File upload
        file = request.files['video_file']
        
        # Validate file type
        ALLOWED_VIDEO_TYPES = {'mp4', 'avi', 'mov', 'wmv', 'flv', 'mkv', 'webm'}
        file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_ext not in ALLOWED_VIDEO_TYPES:
            flash('Invalid video file type. Allowed: MP4, AVI, MOV, WMV, FLV, MKV, WEBM', 'error')
            return redirect(url_for('resources'))
        
        # Create uploads directory
        upload_folder = os.path.join('uploads', 'videos')
        os.makedirs(upload_folder, exist_ok=True)
        
        # Generate unique filename
        import uuid
        unique_filename = f"{user_id}_{uuid.uuid4().hex}.{file_ext}"
        file_path = os.path.join(upload_folder, unique_filename)
        
        # Save file
        file.save(file_path)
        file_size = os.path.getsize(file_path)
        
        # Save to database
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO resources (user_id, title, video_url, description, category, video_type, file_path, file_size) 
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                      (user_id, title, '', description, category, 'upload', file_path, file_size))
        conn.commit()
        conn.close()
        
        flash('Video uploaded successfully!', 'success')
    elif video_url:
        # YouTube URL
        if not title:
            flash('Title is required', 'error')
            return redirect(url_for('resources'))
        
        # Convert YouTube watch URL to embed URL
        if 'youtube.com/watch' in video_url:
            video_id = video_url.split('v=')[1].split('&')[0]
            video_url = f'https://www.youtube.com/embed/{video_id}'
        elif 'youtu.be/' in video_url:
            video_id = video_url.split('youtu.be/')[1].split('?')[0]
            video_url = f'https://www.youtube.com/embed/{video_id}'
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO resources (user_id, title, video_url, description, category, video_type) 
                         VALUES (?, ?, ?, ?, ?, ?)''',
                      (user_id, title, video_url, description, category, 'youtube'))
        conn.commit()
        conn.close()
        
        flash('Resource added successfully!', 'success')
    else:
        flash('Please provide either a YouTube URL or upload a video file', 'error')
    
    return redirect(url_for('resources'))

@app.route('/resources/delete/<int:resource_id>', methods=['POST'])
def delete_resource(resource_id):
    """Delete a resource"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    # Get resource to delete file if it's an upload
    cursor.execute('SELECT * FROM resources WHERE resource_id = ? AND user_id = ?', (resource_id, user_id))
    resource = cursor.fetchone()
    
    if resource and resource['video_type'] == 'upload' and resource['file_path']:
        # Delete file from filesystem
        try:
            if os.path.exists(resource['file_path']):
                os.remove(resource['file_path'])
        except Exception as e:
            print(f"Error deleting file: {e}")
    
    cursor.execute('DELETE FROM resources WHERE resource_id = ? AND user_id = ?', (resource_id, user_id))
    conn.commit()
    conn.close()
    
    flash('Resource deleted successfully!', 'success')
    return redirect(url_for('resources'))

@app.route('/resources/video/<int:resource_id>')
def serve_video(resource_id):
    """Serve uploaded video file"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM resources WHERE resource_id = ?', (resource_id,))
    resource = cursor.fetchone()
    conn.close()
    
    if not resource or not resource['file_path']:
        flash('Video not found', 'error')
        return redirect(url_for('resources'))
    
    return send_file(resource['file_path'], mimetype='video/mp4')

@app.route('/notes')
def notes():
    """Notes page - file uploads"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM notes WHERE user_id = ? ORDER BY created_at DESC', (user_id,))
    user_notes = cursor.fetchall()
    conn.close()
    
    return render_template('notes.html', notes=user_notes)

@app.route('/notes/upload', methods=['POST'])
def upload_note():
    """Upload note file"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    # Check if file was uploaded
    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('notes'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('notes'))
    
    # Get form data
    title = request.form.get('title', file.filename)
    category = request.form.get('category', 'general')
    
    # Allowed file extensions (including videos)
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'csv', 'odt', 'ods', 'odp', 'mp4', 'avi', 'mov', 'wmv', 'flv', 'mkv', 'webm'}
    
    def allowed_file(filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    
    if not allowed_file(file.filename):
        flash('File type not allowed. Allowed: PDF, Word, Excel, PowerPoint, Text, Video files', 'error')
        return redirect(url_for('notes'))
    
    # Create uploads directory if it doesn't exist
    upload_folder = os.path.join('uploads', 'notes')
    os.makedirs(upload_folder, exist_ok=True)
    
    # Generate unique filename
    import uuid
    file_ext = file.filename.rsplit('.', 1)[1].lower()
    unique_filename = f"{user_id}_{uuid.uuid4().hex}.{file_ext}"
    file_path = os.path.join(upload_folder, unique_filename)
    
    # Save file
    file.save(file_path)
    file_size = os.path.getsize(file_path)
    
    # Save to database
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO notes (user_id, title, filename, file_path, file_type, file_size, category) 
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (user_id, title, file.filename, file_path, file_ext, file_size, category))
    conn.commit()
    conn.close()
    
    flash('File uploaded successfully!', 'success')
    return redirect(url_for('notes'))

@app.route('/notes/download/<int:note_id>')
def download_note(note_id):
    """Download note file"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM notes WHERE note_id = ? AND user_id = ?', (note_id, user_id))
    note = cursor.fetchone()
    conn.close()
    
    if not note:
        flash('File not found', 'error')
        return redirect(url_for('notes'))
    
    return send_file(note['file_path'], as_attachment=True, download_name=note['filename'])

@app.route('/notes/view/<int:note_id>')
def view_note(note_id):
    """View note file in browser"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM notes WHERE note_id = ? AND user_id = ?', (note_id, user_id))
    note = cursor.fetchone()
    conn.close()
    
    if not note:
        flash('File not found', 'error')
        return redirect(url_for('notes'))
    
    # Render viewer template
    return render_template('view_file.html', note=note)

@app.route('/notes/serve/<int:note_id>')
def serve_note(note_id):
    """Serve note file with proper MIME type"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM notes WHERE note_id = ? AND user_id = ?', (note_id, user_id))
    note = cursor.fetchone()
    conn.close()
    
    if not note:
        return "File not found", 404
    
    # Determine MIME type based on file extension
    file_ext = note['file_type'].lower()
    mime_types = {
        'pdf': 'application/pdf',
        'txt': 'text/plain',
        'doc': 'application/msword',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'xls': 'application/vnd.ms-excel',
        'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'ppt': 'application/vnd.ms-powerpoint',
        'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        'csv': 'text/csv',
        'mp4': 'video/mp4',
        'avi': 'video/x-msvideo',
        'mov': 'video/quicktime',
        'wmv': 'video/x-ms-wmv',
        'flv': 'video/x-flv',
        'mkv': 'video/x-matroska',
        'webm': 'video/webm',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'gif': 'image/gif'
    }
    
    mimetype = mime_types.get(file_ext, 'application/octet-stream')
    
    return send_file(note['file_path'], mimetype=mimetype, as_attachment=False)

@app.route('/notes/delete/<int:note_id>', methods=['POST'])
def delete_note(note_id):
    """Delete a note file"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM notes WHERE note_id = ? AND user_id = ?', (note_id, user_id))
    note = cursor.fetchone()
    
    if note:
        # Delete file from filesystem
        try:
            if os.path.exists(note['file_path']):
                os.remove(note['file_path'])
        except Exception as e:
            print(f"Error deleting file: {e}")
        
        # Delete from database
        cursor.execute('DELETE FROM notes WHERE note_id = ? AND user_id = ?', (note_id, user_id))
        conn.commit()
        flash('File deleted successfully!', 'success')
    else:
        flash('File not found', 'error')
    
    conn.close()
    return redirect(url_for('notes'))

@app.route('/notes/edit/<int:note_id>', methods=['GET', 'POST'])
def edit_note(note_id):
    """Edit note content"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM notes WHERE note_id = ? AND user_id = ?', (note_id, user_id))
    note = cursor.fetchone()
    
    if not note:
        flash('File not found', 'error')
        conn.close()
        return redirect(url_for('notes'))
    
    if request.method == 'POST':
        # Save edited content
        content = request.form.get('content', '')
        
        # Write content back to file
        try:
            with open(note['file_path'], 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Update file size
            file_size = os.path.getsize(note['file_path'])
            cursor.execute('UPDATE notes SET file_size = ? WHERE note_id = ?', (file_size, note_id))
            conn.commit()
            
            flash('File saved successfully!', 'success')
        except Exception as e:
            flash(f'Error saving file: {str(e)}', 'error')
        
        conn.close()
        return redirect(url_for('view_note', note_id=note_id))
    
    # Read file content for editing
    try:
        with open(note['file_path'], 'r', encoding='utf-8') as f:
            content = f.read()
    except:
        content = ''
    
    conn.close()
    return render_template('edit_note.html', note=note, content=content)

@app.route('/admin/dashboard')
def admin_dashboard():
    """Admin dashboard"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    return render_template('admin/dashboard.html')

@app.route('/admin/users')
def admin_users():
    """Admin user management"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
    users = cursor.fetchall()
    conn.close()
    
    return render_template('admin/users.html', users=users)

@app.route('/admin/logs')
def admin_logs():
    """Admin activity logs"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT l.*, u.username FROM logs l
                     JOIN users u ON l.user_id = u.user_id
                     ORDER BY l.timestamp DESC LIMIT 100''')
    logs = cursor.fetchall()
    conn.close()
    
    return render_template('admin/logs.html', logs=logs)

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    """Delete user"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    if user_id == session['user_id']:
        flash('Cannot delete your own account', 'error')
        return redirect(url_for('admin_users'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM users WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()
    
    flash('User deleted successfully', 'success')
    return redirect(url_for('admin_users'))

if __name__ == '__main__':
    # Initialize database
    if not os.path.exists(DATABASE):
        init_db()
        print("Database initialized!")
    
    print("\n" + "="*60)
    print("️  AI CYBER RANGE - Starting Server")
    print("="*60)
    print("\n Access the application at: http://localhost:5000")
    print("\n Default Credentials:")
    print("   Admin:   admin / admin123")
    print("   Student: student / student123")
    print("\n️  Press CTRL+C to stop the server")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
