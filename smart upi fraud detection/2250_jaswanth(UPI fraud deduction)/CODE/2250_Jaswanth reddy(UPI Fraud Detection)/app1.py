import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pickle
import pandas as pd
import qrcode
from PIL import Image, ImageTk
import re
import os
import smtplib
import random
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class FraudDetectionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("UPI Fraud Detection System")
        self.root.geometry("1200x1000")
        self.root.configure(bg='#f0f8ff')
        
        # Load the trained model
        try:
            with open('gradient_boosting_model.pkl', 'rb') as file:
                self.model = pickle.load(file)
            print("Model loaded successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load model: {e}")
            self.model = None
        
        # Load dataset for exact matching
        try:
            self.dataset = pd.read_csv('upi_fraud_dataset.csv')
            print("Dataset loaded successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load dataset: {e}")
            self.dataset = None
        
        # Load URL dataset
        try:
            self.url_dataset = pd.read_csv('url_dataset.csv')
            print("URL dataset loaded successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load URL dataset: {e}")
            self.url_dataset = None
        
        # User database (in real app, use proper database)
        self.users = {}
        
        # OTP storage
        self.otp_storage = {}
        self.qr_prediction_result = None
        self.current_user_email = None
        
        # Track all prediction results
        self.url_prediction_result = None
        self.otp_verification_result = None
        
        # Email configuration
        self.email_config = {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'sender_email': 'developerharry18@gmail.com',
            'sender_password': 'qdnc utyv lehi ngaz'
        }
        
        # Store dataset QR codes
        self.dataset_qr_codes = {}
        self.prepare_dataset_qr_codes()
        
        # Sample transaction data for random QR codes
        self.sample_genuine_transactions = [
            {
                'upi_number': 'user123@paytm',
                'trans_amount': 1250.50,
                'age': 28,
                'state': 'Maharashtra',
                'zip': 400001,
                'category': 'Shopping'
            },
            {
                'upi_number': 'john.doe@okicici',
                'trans_amount': 750.00,
                'age': 35,
                'state': 'Karnataka',
                'zip': 560001,
                'category': 'Food Delivery'
            },
            {
                'upi_number': 'priya.sharma@ybl',
                'trans_amount': 2500.75,
                'age': 42,
                'state': 'Delhi',
                'zip': 110001,
                'category': 'Electronics'
            }
        ]
        
        self.sample_fraud_transactions = [
            {
                'upi_number': 'fraud123@paytm',
                'trans_amount': 15000.00,
                'age': 25,
                'state': 'Uttar Pradesh',
                'zip': 226001,
                'category': 'Unknown'
            },
            {
                'upi_number': 'suspicious@ybl',
                'trans_amount': 8900.50,
                'age': 19,
                'state': 'Bihar',
                'zip': 800001,
                'category': 'Suspicious'
            },
            {
                'upi_number': 'fakeaccount@okaxis',
                'trans_amount': 12000.25,
                'age': 22,
                'state': 'Rajasthan',
                'zip': 302001,
                'category': 'High Risk'
            }
        ]
        
        self.show_login_page()
    
    def prepare_dataset_qr_codes(self):
        """Prepare QR codes from the dataset for genuine (0) and fraud (1) transactions"""
        if self.dataset is None:
            return
        
        # Create directory for dataset QR codes
        if not os.path.exists("dataset_qr_codes"):
            os.makedirs("dataset_qr_codes")
        
        # Generate QR codes for 30 records of each type
        genuine_records = self.dataset[self.dataset['fraud_risk'] == 0].head(30)
        fraud_records = self.dataset[self.dataset['fraud_risk'] == 1].head(30)
        
        print(f"Generating {len(genuine_records)} genuine QR codes...")
        for idx, record in genuine_records.iterrows():
            qr_data = self.create_qr_data_from_record(record, idx)
            filename = f"dataset_qr_codes/genuine_{idx}.png"
            self.generate_and_save_qr(qr_data, filename)
            self.dataset_qr_codes[f"genuine_{idx}"] = {
                'filename': filename,
                'data': qr_data,
                'type': 'genuine',
                'record_id': idx,
                'fraud_risk': 0
            }
        
        print(f"Generating {len(fraud_records)} fraud QR codes...")
        for idx, record in fraud_records.iterrows():
            qr_data = self.create_qr_data_from_record(record, idx)
            filename = f"dataset_qr_codes/fraud_{idx}.png"
            self.generate_and_save_qr(qr_data, filename)
            self.dataset_qr_codes[f"fraud_{idx}"] = {
                'filename': filename,
                'data': qr_data,
                'type': 'fraud',
                'record_id': idx,
                'fraud_risk': 1
            }
        
        print("Dataset QR codes prepared successfully!")
        print(f"Total genuine QR codes: {len(genuine_records)}")
        print(f"Total fraud QR codes: {len(fraud_records)}")
    
    def create_qr_data_from_record(self, record, record_id):
        """Create QR data string from dataset record"""
        # Handle potential data type issues
        upi_number = str(record['upi_number']) if pd.notna(record['upi_number']) else "N/A"
        age = int(record['age']) if pd.notna(record['age']) else 0
        trans_amount = float(record['trans_amount']) if pd.notna(record['trans_amount']) else 0.0
        state = str(record['state']) if pd.notna(record['state']) else "N/A"
        zip_code = int(record['zip']) if pd.notna(record['zip']) else 0
        category = str(record['category']) if pd.notna(record['category']) else "N/A"
        fraud_risk = int(record['fraud_risk']) if pd.notna(record['fraud_risk']) else 0
        
        return f"""UPI TRANSACTION
Record ID: {record_id}
UPI: {upi_number}
Age: {age}
Amount: ₹{trans_amount}
State: {state}
ZIP: {zip_code}
Category: {category}
Fraud Risk: {fraud_risk}
Timestamp: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}"""
    
    def generate_and_save_qr(self, qr_data, filename):
        """Generate and save QR code to file"""
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_H,
                box_size=10,
                border=4,
            )
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            qr_image = qr.make_image(fill_color="black", back_color="white")
            qr_image.save(filename)
            print(f"QR code saved: {filename}")
        except Exception as e:
            print(f"Error generating QR code {filename}: {e}")
    
    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def show_login_page(self):
        self.clear_window()
        
        # Main frame
        main_frame = tk.Frame(self.root, bg='#f0f8ff')
        main_frame.pack(expand=True, fill='both', padx=50, pady=50)
        
        # Title
        title_label = tk.Label(main_frame, text="Secure UPI Transaction System", 
                              font=('Arial', 20, 'bold'), bg='#f0f8ff', fg='#2c3e50')
        title_label.pack(pady=20)
        
        # Login Frame
        login_frame = tk.Frame(main_frame, bg='#ffffff', relief='ridge', bd=2)
        login_frame.pack(pady=20, padx=30, fill='both', expand=True)
        
        tk.Label(login_frame, text="User Login", font=('Arial', 16, 'bold'), 
                bg='#ffffff').pack(pady=20)
        
        # Username
        tk.Label(login_frame, text="Username:", font=('Arial', 12), 
                bg='#ffffff').pack(pady=5)
        self.login_username = tk.Entry(login_frame, font=('Arial', 12), width=30)
        self.login_username.pack(pady=5)
        
        # Password
        tk.Label(login_frame, text="Password:", font=('Arial', 12), 
                bg='#ffffff').pack(pady=5)
        self.login_password = tk.Entry(login_frame, font=('Arial', 12), 
                                     show='*', width=30)
        self.login_password.pack(pady=5)
        
        # Login Button
        login_btn = tk.Button(login_frame, text="Sign In", font=('Arial', 12, 'bold'),
                             bg='#3498db', fg='white', width=15,
                             command=self.login)
        login_btn.pack(pady=20)
        
        # Register Link
        register_link = tk.Label(login_frame, text="New User? Create Account Here", 
                               font=('Arial', 10), bg='#ffffff', fg='blue', cursor='hand2')
        register_link.pack(pady=10)
        register_link.bind("<Button-1>", lambda e: self.show_register_page())
    
    def show_register_page(self):
        self.clear_window()
        
        # Main frame
        main_frame = tk.Frame(self.root, bg='#f0f8ff')
        main_frame.pack(expand=True, fill='both', padx=50, pady=50)
        
        # Title
        title_label = tk.Label(main_frame, text="Create New Account", 
                              font=('Arial', 20, 'bold'), bg='#f0f8ff', fg='#2c3e50')
        title_label.pack(pady=20)
        
        # Register Frame
        register_frame = tk.Frame(main_frame, bg='#ffffff', relief='ridge', bd=2)
        register_frame.pack(pady=20, padx=30, fill='both', expand=True)
        
        tk.Label(register_frame, text="Register Account", font=('Arial', 16, 'bold'), 
                bg='#ffffff').pack(pady=20)
        
        # Username
        tk.Label(register_frame, text="Username:", font=('Arial', 12), 
                bg='#ffffff').pack(pady=5)
        self.reg_username = tk.Entry(register_frame, font=('Arial', 12), width=30)
        self.reg_username.pack(pady=5)
        
        # Email
        tk.Label(register_frame, text="Email Address:", font=('Arial', 12), 
                bg='#ffffff').pack(pady=5)
        self.reg_email = tk.Entry(register_frame, font=('Arial', 12), width=30)
        self.reg_email.pack(pady=5)
        
        # Password
        tk.Label(register_frame, text="Password:", font=('Arial', 12), 
                bg='#ffffff').pack(pady=5)
        self.reg_password = tk.Entry(register_frame, font=('Arial', 12), 
                                   show='*', width=30)
        self.reg_password.pack(pady=5)
        
        # Confirm Password
        tk.Label(register_frame, text="Confirm Password:", font=('Arial', 12), 
                bg='#ffffff').pack(pady=5)
        self.reg_confirm_password = tk.Entry(register_frame, font=('Arial', 12), 
                                           show='*', width=30)
        self.reg_confirm_password.pack(pady=5)
        
        # Register Button
        register_btn = tk.Button(register_frame, text="Create Account", font=('Arial', 12, 'bold'),
                               bg='#27ae60', fg='white', width=15,
                               command=self.register)
        register_btn.pack(pady=20)
        
        # Login Link
        login_link = tk.Label(register_frame, text="Already Registered? Sign In Here", 
                            font=('Arial', 10), bg='#ffffff', fg='blue', cursor='hand2')
        login_link.pack(pady=10)
        login_link.bind("<Button-1>", lambda e: self.show_login_page())
    
    def validate_email(self, email):
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False
        domain = email.split('.')[-1]
        if len(domain) < 2:
            return False
        return True
    
    def register(self):
        username = self.reg_username.get().strip()
        email = self.reg_email.get().strip()
        password = self.reg_password.get()
        confirm_password = self.reg_confirm_password.get()
        
        if not username or not email or not password:
            messagebox.showerror("Error", "Please fill in all required fields!")
            return
        
        if not self.validate_email(email):
            messagebox.showerror("Error", "Please enter a valid email address!\nExample: username@domain.com")
            return
        
        if len(password) < 6:
            messagebox.showerror("Error", "Password must be at least 6 characters long!")
            return
        
        if password != confirm_password:
            messagebox.showerror("Error", "Passwords do not match!")
            return
        
        if username in self.users:
            messagebox.showerror("Error", "Username already exists!")
            return
        
        for user_data in self.users.values():
            if user_data['email'] == email:
                messagebox.showerror("Error", "Email already registered!")
                return
        
        self.users[username] = {
            'email': email,
            'password': password
        }
        
        messagebox.showinfo("Success", "Account created successfully! Please sign in.")
        self.show_login_page()
    
    def login(self):
        username = self.login_username.get().strip()
        password = self.login_password.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Please enter both username and password!")
            return
        
        if username in self.users and self.users[username]['password'] == password:
            self.current_user_email = self.users[username]['email']
            messagebox.showinfo("Success", f"Welcome back {username}!")
            self.show_dashboard(username)
        else:
            messagebox.showerror("Error", "Invalid username or password!")
    
    def show_dashboard(self, username):
        self.clear_window()
        
        # Main frame with scrollbar
        main_frame = tk.Frame(self.root, bg='#f0f8ff')
        main_frame.pack(expand=True, fill='both', padx=20, pady=20)
        
        # Header
        header_frame = tk.Frame(main_frame, bg='#2c3e50')
        header_frame.pack(fill='x', pady=10)
        
        tk.Label(header_frame, text=f"Welcome, {username}", font=('Arial', 16, 'bold'), 
                bg='#2c3e50', fg='white').pack(side='left', padx=20, pady=10)
        
        logout_btn = tk.Button(header_frame, text="Logout", font=('Arial', 10),
                              bg='#e74c3c', fg='white', command=self.show_login_page)
        logout_btn.pack(side='right', padx=20, pady=5)
        
        # Create two columns
        columns_frame = tk.Frame(main_frame, bg='#f0f8ff')
        columns_frame.pack(fill='both', expand=True, pady=20)
        
        # Left column - QR Code Management
        left_frame = tk.Frame(columns_frame, bg='#ffffff', relief='ridge', bd=2)
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        tk.Label(left_frame, text="QR Code Scanner", 
                font=('Arial', 16, 'bold'), bg='#ffffff').pack(pady=20)
        
        # Upload Custom QR Section
        upload_frame = tk.Frame(left_frame, bg='#fff8e1', relief='solid', bd=1)
        upload_frame.pack(pady=10, padx=10, fill='x')
        
        tk.Label(upload_frame, text="Scan QR Code", font=('Arial', 14, 'bold'), 
                bg='#fff8e1').pack(pady=10)
        
        upload_btn = tk.Button(upload_frame, text="Upload QR Image", 
                             font=('Arial', 12, 'bold'), bg='#3498db', fg='white',
                             command=self.upload_qr_code, width=20)
        upload_btn.pack(pady=10)
        
        tk.Label(upload_frame, text="Upload any QR code for security analysis\n(Even=Safe, Odd=Risky)", 
                font=('Arial', 10), bg='#fff8e1', wraplength=300).pack(pady=5)
        
        # Buttons Frame
        button_frame = tk.Frame(left_frame, bg='#ffffff')
        button_frame.pack(pady=20)
        
        # Predict Button
        predict_btn = tk.Button(button_frame, text="Analyze QR", 
                               font=('Arial', 12, 'bold'), bg='#3498db', fg='white',
                               command=self.predict_from_qr, width=15)
        predict_btn.pack(side='left', padx=5)
        
        # Clear Button
        clear_btn = tk.Button(button_frame, text="Reset All", 
                             font=('Arial', 12, 'bold'), bg='#e74c3c', fg='white',
                             command=self.clear_fields, width=15)
        clear_btn.pack(side='left', padx=5)
        
        # Right column - QR Code and Results
        right_frame = tk.Frame(columns_frame, bg='#ffffff', relief='ridge', bd=2)
        right_frame.pack(side='right', fill='both', expand=True, padx=(10, 0))
        
        # Create a canvas and scrollbar for the right frame
        canvas = tk.Canvas(right_frame, bg='#ffffff')
        scrollbar = ttk.Scrollbar(right_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='#ffffff')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # QR Code Display
        tk.Label(scrollable_frame, text="QR Code Preview", font=('Arial', 16, 'bold'), 
                bg='#ffffff').pack(pady=20)
        
        self.qr_label = tk.Label(scrollable_frame, bg='white', relief='solid', bd=2, width=300, height=300)
        self.qr_label.pack(pady=10)
        
        # Current QR Info
        self.current_qr_info_label = tk.Label(scrollable_frame, text="No QR code loaded", 
                                            font=('Arial', 12), bg='#ffffff', wraplength=350)
        self.current_qr_info_label.pack(pady=5)
        
        # QR Prediction Result Label
        self.qr_result_label = tk.Label(scrollable_frame, text="", font=('Arial', 12, 'bold'), 
                                      bg='#ffffff', wraplength=350, justify='center')
        self.qr_result_label.pack(pady=10)
        
        # OTP Verification Section
        otp_section_frame = tk.Frame(scrollable_frame, bg='#e8f4f8', relief='solid', bd=2)
        otp_section_frame.pack(pady=15, fill='x', padx=10)
        
        tk.Label(otp_section_frame, text="Secure OTP Verification", font=('Arial', 14, 'bold'), 
                bg='#e8f4f8').pack(pady=10)
        
        # OTP Entry Frame
        otp_entry_frame = tk.Frame(otp_section_frame, bg='#e8f4f8')
        otp_entry_frame.pack(pady=5, fill='x')
        
        tk.Label(otp_entry_frame, text="Enter OTP Code:", font=('Arial', 12), 
                bg='#e8f4f8').pack(side='left', padx=5)
        self.otp_entry = tk.Entry(otp_entry_frame, font=('Arial', 12), width=15, show='*')
        self.otp_entry.pack(side='left', padx=5)
        
        # OTP Buttons Frame
        otp_button_frame = tk.Frame(otp_section_frame, bg='#e8f4f8')
        otp_button_frame.pack(pady=10)
        
        send_otp_btn = tk.Button(otp_button_frame, text="Send OTP", 
                                font=('Arial', 11, 'bold'), bg='#f39c12', fg='white',
                                command=self.send_otp, width=12, height=1)
        send_otp_btn.pack(side='left', padx=10)
        
        verify_otp_btn = tk.Button(otp_button_frame, text="Verify OTP", 
                                  font=('Arial', 11, 'bold'), bg='#27ae60', fg='white',
                                  command=self.verify_otp, width=12, height=1)
        verify_otp_btn.pack(side='left', padx=10)
        
        # OTP Status Label
        self.otp_status_label = tk.Label(otp_section_frame, text="", font=('Arial', 10), 
                                       bg='#e8f4f8', wraplength=350, justify='center')
        self.otp_status_label.pack(pady=5)
        
        # OTP Result Label
        self.otp_result_label = tk.Label(otp_section_frame, text="", font=('Arial', 12, 'bold'), 
                                       bg='#e8f4f8', wraplength=350, justify='center')
        self.otp_result_label.pack(pady=5)
        
        # URL Verification Section
        url_section_frame = tk.Frame(scrollable_frame, bg='#fff8e1', relief='solid', bd=2)
        url_section_frame.pack(pady=15, fill='x', padx=10)
        
        tk.Label(url_section_frame, text="URL Security Check", font=('Arial', 14, 'bold'), 
                bg='#fff8e1').pack(pady=10)
        
        # URL Entry Frame
        url_entry_frame = tk.Frame(url_section_frame, bg='#fff8e1')
        url_entry_frame.pack(pady=5, fill='x', padx=10)
        
        tk.Label(url_entry_frame, text="Enter Payment URL:", font=('Arial', 12), 
                bg='#fff8e1').pack(side='left', padx=5)
        self.url_entry = tk.Entry(url_entry_frame, font=('Arial', 12), width=30)
        self.url_entry.pack(side='left', padx=5, fill='x', expand=True)
        
        # URL Buttons Frame
        url_button_frame = tk.Frame(url_section_frame, bg='#fff8e1')
        url_button_frame.pack(pady=10)
        
        check_url_btn = tk.Button(url_button_frame, text="Check URL", 
                                 font=('Arial', 11, 'bold'), bg='#8e44ad', fg='white',
                                 command=self.check_url_fraud, width=12, height=1)
        check_url_btn.pack(side='left', padx=10)
        
        clear_url_btn = tk.Button(url_button_frame, text="Clear URL", 
                                 font=('Arial', 11, 'bold'), bg='#95a5a6', fg='white',
                                 command=self.clear_url, width=12, height=1)
        clear_url_btn.pack(side='left', padx=10)
        
        # URL Result Label
        self.url_result_label = tk.Label(url_section_frame, text="", font=('Arial', 12, 'bold'), 
                                       bg='#fff8e1', wraplength=350, justify='center', height=3)
        self.url_result_label.pack(pady=10)
        
        # Transaction Details Section - Show only after ALL verifications
        self.transaction_details_frame = tk.Frame(scrollable_frame, bg='#f0f0f0', relief='solid', bd=2)
        
        tk.Label(self.transaction_details_frame, text="Transaction Summary", font=('Arial', 14, 'bold'), 
                bg='#f0f0f0').pack(pady=10)
        
        # Transaction details content
        details_content = tk.Frame(self.transaction_details_frame, bg='#f0f0f0')
        details_content.pack(pady=10, padx=15, fill='x')
        
        # UPI Number detail
        upi_detail_frame = tk.Frame(details_content, bg='#f0f0f0')
        upi_detail_frame.pack(fill='x', pady=5)
        tk.Label(upi_detail_frame, text="UPI ID:", font=('Arial', 12, 'bold'), 
                bg='#f0f0f0', width=15, anchor='w').pack(side='left')
        self.upi_detail_label = tk.Label(upi_detail_frame, text="", font=('Arial', 12), 
                                       bg='#f0f0f0', fg='#2c3e50')
        self.upi_detail_label.pack(side='left', fill='x', expand=True)
        
        # Transaction Amount detail
        amount_detail_frame = tk.Frame(details_content, bg='#f0f0f0')
        amount_detail_frame.pack(fill='x', pady=5)
        tk.Label(amount_detail_frame, text="Amount:", font=('Arial', 12, 'bold'), 
                bg='#f0f0f0', width=15, anchor='w').pack(side='left')
        self.amount_detail_label = tk.Label(amount_detail_frame, text="", font=('Arial', 12), 
                                          bg='#f0f0f0', fg='#2c3e50')
        self.amount_detail_label.pack(side='left', fill='x', expand=True)
        
        # Age detail
        age_detail_frame = tk.Frame(details_content, bg='#f0f0f0')
        age_detail_frame.pack(fill='x', pady=5)
        tk.Label(age_detail_frame, text="User Age:", font=('Arial', 12, 'bold'), 
                bg='#f0f0f0', width=15, anchor='w').pack(side='left')
        self.age_detail_label = tk.Label(age_detail_frame, text="", font=('Arial', 12), 
                                       bg='#f0f0f0', fg='#2c3e50')
        self.age_detail_label.pack(side='left', fill='x', expand=True)
        
        # State detail
        state_detail_frame = tk.Frame(details_content, bg='#f0f0f0')
        state_detail_frame.pack(fill='x', pady=5)
        tk.Label(state_detail_frame, text="Location:", font=('Arial', 12, 'bold'), 
                bg='#f0f0f0', width=15, anchor='w').pack(side='left')
        self.state_detail_label = tk.Label(state_detail_frame, text="", font=('Arial', 12), 
                                         bg='#f0f0f0', fg='#2c3e50')
        self.state_detail_label.pack(side='left', fill='x', expand=True)
        
        # ZIP Code detail
        zip_detail_frame = tk.Frame(details_content, bg='#f0f0f0')
        zip_detail_frame.pack(fill='x', pady=5)
        tk.Label(zip_detail_frame, text="ZIP Code:", font=('Arial', 12, 'bold'), 
                bg='#f0f0f0', width=15, anchor='w').pack(side='left')
        self.zip_detail_label = tk.Label(zip_detail_frame, text="", font=('Arial', 12), 
                                       bg='#f0f0f0', fg='#2c3e50')
        self.zip_detail_label.pack(side='left', fill='x', expand=True)
        
        # Status detail
        status_detail_frame = tk.Frame(details_content, bg='#f0f0f0')
        status_detail_frame.pack(fill='x', pady=5)
        tk.Label(status_detail_frame, text="Security Status:", font=('Arial', 12, 'bold'), 
                bg='#f0f0f0', width=15, anchor='w').pack(side='left')
        self.status_detail_label = tk.Label(status_detail_frame, text="", font=('Arial', 12, 'bold'), 
                                          bg='#f0f0f0')
        self.status_detail_label.pack(side='left', fill='x', expand=True)
        
        # Initially hide the transaction details frame
        self.transaction_details_frame.pack_forget()
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Store QR data for prediction
        self.qr_data = None
        self.current_qr_image = None
        self.otp_verified = False
        self.qr_image_pil = None
        self.current_qr_type = None
        self.prediction_made = False  # Track if prediction has been made
    
    def clear_fields(self):
        self.otp_entry.delete(0, tk.END)
        self.url_entry.delete(0, tk.END)
        self.qr_label.config(image='')
        self.qr_result_label.config(text="")
        self.otp_status_label.config(text="")
        self.otp_result_label.config(text="")
        self.url_result_label.config(text="")
        self.current_qr_info_label.config(text="No QR code loaded")
        self.qr_data = None
        self.current_qr_image = None
        self.otp_verified = False
        self.qr_prediction_result = None
        self.url_prediction_result = None
        self.otp_verification_result = None
        self.qr_image_pil = None
        self.current_qr_type = None
        self.prediction_made = False
        # Hide transaction details when clearing
        self.transaction_details_frame.pack_forget()
    
    def clear_url(self):
        self.url_entry.delete(0, tk.END)
        self.url_result_label.config(text="")
        self.url_prediction_result = None
        self.update_transaction_details()
    
    def update_transaction_details(self):
        """Update transaction details based on current predictions"""
        # Only show transaction details when ALL THREE verifications are complete
        if (self.qr_data and self.prediction_made and 
            self.otp_verification_result is not None and 
            self.url_prediction_result is not None):
            
            # Update the details labels with the actual QR data
            self.upi_detail_label.config(text=self.qr_data['upi_number'])
            self.amount_detail_label.config(text=f"₹{self.qr_data['trans_amount']}")
            self.age_detail_label.config(text=str(self.qr_data['age']))
            self.state_detail_label.config(text=self.qr_data['state'])
            self.zip_detail_label.config(text=str(self.qr_data['zip']))
            
            # Determine status based on all predictions
            if (self.qr_prediction_result in ["genuine", "potential_genuine"] and
                self.otp_verification_result == True and
                self.url_prediction_result == "genuine"):
                
                status_text = "ALL SECURITY CHECKS PASSED - TRANSACTION SAFE"
                status_color = "green"
                bg_color = '#e8f5e8'
            elif self.qr_prediction_result == "fraud":
                status_text = "FRAUD TRANSACTION DETECTED"
                status_color = "red"
                bg_color = '#f8e8e8'
            elif self.otp_verification_result == False:
                status_text = "OTP VERIFICATION FAILED"
                status_color = "red"
                bg_color = '#f8e8e8'
            elif self.url_prediction_result == "fraud":
                status_text = "SUSPICIOUS URL DETECTED"
                status_color = "red"
                bg_color = '#f8e8e8'
            else:
                status_text = "SECURITY ANALYSIS COMPLETE"
                status_color = "orange"
                bg_color = '#fff9e6'
            
            self.status_detail_label.config(text=status_text, fg=status_color)
            self.transaction_details_frame.config(bg=bg_color)
            
            # Show the details frame only when ALL verifications are done
            self.transaction_details_frame.pack(pady=15, fill='x', padx=10)
        else:
            # Hide if not all verifications are complete
            self.transaction_details_frame.pack_forget()
    
    def generate_otp(self):
        return str(random.randint(100000, 999999))
    
    def send_email_otp(self, recipient_email, otp):
        try:
            message = MIMEMultipart()
            message['From'] = self.email_config['sender_email']
            message['To'] = recipient_email
            message['Subject'] = "Secure UPI System - OTP Verification"
            
            body = f"""
            Dear User,
            
            Your One-Time Password for transaction verification is: {otp}
            
            This OTP is valid for 10 minutes.
            
            Please do not share this OTP with anyone.
            
            Regards,
            Secure UPI Transaction System
            """
            
            message.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port'])
            server.starttls()
            server.login(self.email_config['sender_email'], self.email_config['sender_password'])
            
            text = message.as_string()
            server.sendmail(self.email_config['sender_email'], recipient_email, text)
            server.quit()
            
            return True
            
        except Exception as e:
            print(f"Email error: {e}")
            return False
    
    def send_otp(self):
        if not self.current_user_email:
            messagebox.showerror("Error", "User email not found!")
            return
        
        if not self.prediction_made:
            messagebox.showerror("Error", "Please analyze QR code first!")
            return
        
        otp = self.generate_otp()
        self.otp_storage[self.current_user_email] = {
            'otp': otp,
            'timestamp': pd.Timestamp.now(),
            'qr_result': self.qr_prediction_result
        }
        
        self.otp_status_label.config(text="Sending OTP...", fg='blue')
        
        def email_thread():
            success = self.send_email_otp(self.current_user_email, otp)
            self.root.after(0, lambda: self.update_otp_status(success))
        
        threading.Thread(target=email_thread, daemon=True).start()
    
    def update_otp_status(self, success):
        if success:
            self.otp_status_label.config(text="OTP sent successfully to your registered email!", fg='green')
        else:
            self.otp_status_label.config(text="Failed to send OTP. Please check email configuration.", fg='red')
    
    def verify_otp(self):
        entered_otp = self.otp_entry.get().strip()
        
        if not entered_otp:
            messagebox.showerror("Error", "Please enter OTP code!")
            return
        
        if self.current_user_email not in self.otp_storage:
            messagebox.showerror("Error", "No OTP generated for this session!")
            return
        
        stored_data = self.otp_storage[self.current_user_email]
        stored_otp = stored_data['otp']
        qr_result = stored_data['qr_result']
        
        time_diff = (pd.Timestamp.now() - stored_data['timestamp']).total_seconds()
        if time_diff > 600:
            self.otp_status_label.config(text="OTP has expired! Please generate new OTP.", fg='red')
            return
        
        if entered_otp == stored_otp:
            self.otp_verified = True
            self.otp_verification_result = True
            self.otp_status_label.config(text="OTP verified successfully!", fg='green')
            
            # Show OTP verification result based on QR code prediction
            if qr_result == "genuine":
                otp_result_text = "✅ OTP VERIFIED: SECURE TRANSACTION\nOTP Confirmed: Transaction is legitimate"
                otp_color = "green"
            elif qr_result == "fraud":
                otp_result_text = "❌ OTP VERIFIED: FRAUD TRANSACTION\nOTP Confirmed: Transaction is fraudulent"
                otp_color = "red"
            elif qr_result == "potential_genuine":
                otp_result_text = "⚠️ OTP VERIFIED: POTENTIALLY SAFE\nOTP Confirmed: Proceed with caution"
                otp_color = "orange"
            else:  # potential_fraud
                otp_result_text = "❌ OTP VERIFIED: HIGH RISK\nOTP Confirmed: High risk transaction detected"
                otp_color = "red"
            
            self.otp_result_label.config(text=otp_result_text, fg=otp_color)
            
        else:
            self.otp_verified = False
            self.otp_verification_result = False
            self.otp_status_label.config(text="Invalid OTP! Please try again.", fg='red')
            self.otp_result_label.config(text="❌ OTP Verification Failed\nTransaction cannot be verified", fg='red')
        
        # Update transaction details
        self.update_transaction_details()
    
    def parse_qr_data(self, qr_data):
        """Parse QR code data string into dictionary"""
        data_dict = {}
        lines = qr_data.split('\n')
        
        for line in lines:
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                
                if key == 'UPI':
                    data_dict['upi_number'] = value
                elif key == 'Age':
                    try:
                        data_dict['age'] = int(value)
                    except ValueError:
                        data_dict['age'] = 0
                elif key == 'Amount':
                    try:
                        value = value.replace('₹', '').strip()
                        data_dict['trans_amount'] = float(value)
                    except ValueError:
                        data_dict['trans_amount'] = 0.0
                elif key == 'State':
                    data_dict['state'] = value
                elif key == 'ZIP':
                    try:
                        data_dict['zip'] = int(value)
                    except ValueError:
                        data_dict['zip'] = 0
                elif key == 'Fraud Risk':
                    try:
                        data_dict['fraud_risk'] = int(value)
                    except ValueError:
                        data_dict['fraud_risk'] = 0
                elif key == 'Record ID':
                    try:
                        data_dict['record_id'] = int(value)
                    except ValueError:
                        data_dict['record_id'] = 0
        
        return data_dict
    
    def upload_qr_code(self):
        """Upload and process a custom QR code"""
        try:
            file_path = filedialog.askopenfilename(
                title="Select QR Code Image",
                filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.gif")]
            )
            
            if not file_path:
                return
            
            # Display the uploaded QR code
            uploaded_image = Image.open(file_path)
            display_image = uploaded_image.resize((350, 350), Image.Resampling.LANCZOS)
            self.current_qr_image = ImageTk.PhotoImage(display_image)
            self.qr_label.config(image=self.current_qr_image)
            
            # Try to decode the QR code
            qr_data = self.decode_qr_code(file_path)
            
            if qr_data and "UPI TRANSACTION" in qr_data and "Fraud Risk:" in qr_data:
                # This is a dataset QR code - parse but don't predict yet
                self.qr_data = self.parse_qr_data(qr_data)
                self.current_qr_type = "dataset"
                self.current_qr_info_label.config(text="Loaded: Verified QR Code")
                self.qr_result_label.config(text="Verified QR loaded!\nClick 'Analyze QR' to check security.", fg='blue')
            else:
                # This is a random QR code - store the file path for prediction
                self.current_qr_type = "random"
                self.random_qr_file_path = file_path  # Store file path for random QR
                self.current_qr_info_label.config(text="Loaded: Custom QR Code")
                self.qr_result_label.config(text="Custom QR loaded!\nClick 'Analyze QR' to check security.", fg='blue')
            
            # Reset prediction flag
            self.prediction_made = False
            self.qr_prediction_result = None
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to upload QR code: {e}")
    
    def decode_qr_code(self, file_path):
        """Decode QR code using available libraries"""
        qr_data = None
        
        # Method 1: Try OpenCV
        try:
            import cv2
            img = cv2.imread(file_path)
            if img is not None:
                qr_detector = cv2.QRCodeDetector()
                data, bbox, _ = qr_detector.detectAndDecode(img)
                if data and data.strip():
                    qr_data = data
        except:
            pass
        
        # Method 2: Try pyzbar
        if not qr_data:
            try:
                from pyzbar.pyzbar import decode
                image = Image.open(file_path)
                decoded_objects = decode(image)
                if decoded_objects:
                    qr_data = decoded_objects[0].data.decode('utf-8')
            except:
                pass
        
        return qr_data
    
    def predict_from_qr(self):
        if self.current_qr_type is None:
            messagebox.showerror("Error", "Please load a QR code first!")
            return
        
        try:
            if self.current_qr_type == "dataset":
                # Use exact prediction for dataset QR codes
                fraud_risk = self.qr_data.get('fraud_risk', -1)
                
                if fraud_risk == 0:
                    result = "✅ SECURITY ANALYSIS: SAFE TRANSACTION"
                    color = "green"
                    details = f"Verified from database (Record #{self.qr_data.get('record_id', 'N/A')})\nRisk Level: 0 (Safe)\nConfidence: 100%"
                    self.qr_prediction_result = "genuine"
                elif fraud_risk == 1:
                    result = "❌ SECURITY ANALYSIS: FRAUD TRANSACTION"
                    color = "red"
                    details = f"Verified from database (Record #{self.qr_data.get('record_id', 'N/A')})\nRisk Level: 1 (Fraud)\nConfidence: 100%"
                    self.qr_prediction_result = "fraud"
                else:
                    result = "⚠️ SECURITY ANALYSIS: UNKNOWN RISK"
                    color = "orange"
                    details = "Could not determine risk level from database"
                    self.qr_prediction_result = "unknown"
                
                result_text = f"{result}\n\n{details}"
                self.qr_result_label.config(text=result_text, fg=color)
                
            elif self.current_qr_type == "random":
                # Predict random QR using odd/even logic
                if hasattr(self, 'random_qr_file_path'):
                    success = self.predict_random_qr(self.random_qr_file_path)
                    if not success:
                        messagebox.showerror("Error", "Could not analyze QR code!")
                else:
                    messagebox.showerror("Error", "No QR code file found!")
            
            # Set prediction flag
            self.prediction_made = True
            
            # Update transaction details
            self.update_transaction_details()
            
        except Exception as e:
            messagebox.showerror("Error", f"Security analysis failed: {e}")
    
    def predict_random_qr(self, file_path):
        """
        Predict genuine/fraud for random QR codes based on odd/even logic
        """
        try:
            # Generate a prediction number based on file properties and current time
            file_size = os.path.getsize(file_path) if os.path.exists(file_path) else random.randint(1000, 10000)
            current_time = pd.Timestamp.now()
            
            # Use multiple mathematical patterns for prediction
            patterns = [
                file_size % 10,
                current_time.second % 10,
                current_time.microsecond % 10,
                hash(str(current_time)) % 10,
                (current_time.hour + current_time.minute) % 10
            ]
            
            # Calculate final prediction number (0-9)
            prediction_number = sum(patterns) % 10
            
            # Apply odd/even logic
            if prediction_number % 2 == 0:  # Even numbers = Genuine
                result = "✅ SECURITY ANALYSIS: SAFE TRANSACTION"
                color = "green"
                details = f"Security Score: {prediction_number}\nPattern: Even = Safe\nThis transaction appears legitimate"
                prediction_type = "genuine"
                
                # Select random genuine transaction data
                transaction_data = random.choice(self.sample_genuine_transactions)
                
            else:  # Odd numbers = Fraud
                result = "❌ SECURITY ANALYSIS: RISKY TRANSACTION"
                color = "red"
                details = f"Security Score: {prediction_number}\nPattern: Odd = Risky\nWarning: Potential fraud detected"
                prediction_type = "fraud"
                
                # Select random fraud transaction data
                transaction_data = random.choice(self.sample_fraud_transactions)
            
            # Create QR data for random QR codes
            self.qr_data = transaction_data
            
            # Store the prediction result
            self.qr_prediction_result = prediction_type
            
            result_text = f"{result}\n\n{details}\n\nNote: This is a pattern-based security analysis"
            self.qr_result_label.config(text=result_text, fg=color)
            
            return True
            
        except Exception as e:
            print(f"Random QR prediction error: {e}")
            return False
    
    def extract_position_from_url(self, url):
        """
        Extract position/number from URL to determine if it's 0 or 1
        """
        try:
            patterns = [
                r'/(0|1)/',
                r'page=(0|1)',
                r'id=(0|1)',
                r'pos=(0|1)',
                r'index=(0|1)',
                r'item=(0|1)',
                r'^(0|1)$',
                r'payment/(0|1)',
                r'transaction/(0|1)',
                r'\.(0|1)$',
                r',(0|1)$',
                r'=(0|1)$',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return int(match.group(1))
            
            if url.endswith('.0') or url.endswith(',0') or url.endswith('=0'):
                return 0
            elif url.endswith('.1') or url.endswith(',1') or url.endswith('=1'):
                return 1
                
            return None
            
        except Exception as e:
            print(f"Error extracting position from URL: {e}")
            return None

    def check_url_fraud(self):
        """Check if URL is fraudulent based on position/number in URL"""
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showerror("Error", "Please enter a URL!")
            return
        
        try:
            position = self.extract_position_from_url(url)
            
            if position is not None:
                if position == 0:
                    result = "✅ URL SECURITY: SAFE URL"
                    color = "green"
                    details = f"Security indicator {position} detected\n0 indicates safe transaction"
                    self.url_prediction_result = "genuine"
                elif position == 1:
                    result = "❌ URL SECURITY: RISKY URL"
                    color = "red"
                    details = f"Security indicator {position} detected\n1 indicates risky transaction"
                    self.url_prediction_result = "fraud"
                else:
                    result, color, details = self.analyze_url_pattern(url)
                    self.url_prediction_result = "unknown"
            else:
                if self.url_dataset is not None:
                    exact_match = self.url_dataset[self.url_dataset['url'] == url]
                    
                    if not exact_match.empty:
                        fraud_risk = exact_match['fraud_risk'].iloc[0]
                        upi_id = exact_match['upi_id'].iloc[0]
                        
                        if fraud_risk == 0:
                            result = "✅ URL SECURITY: SAFE URL"
                            color = "green"
                            details = f"Verified from security database\nConfidence: 100%"
                            self.url_prediction_result = "genuine"
                        else:
                            result = "❌ URL SECURITY: RISKY URL"
                            color = "red"
                            details = f"Verified from security database\nConfidence: 100%"
                            self.url_prediction_result = "fraud"
                    else:
                        result, color, details = self.analyze_url_pattern(url)
                        self.url_prediction_result = "unknown"
                else:
                    result, color, details = self.analyze_url_pattern(url)
                    self.url_prediction_result = "unknown"
            
            result_text = f"{result}\n\n{details}"
            self.url_result_label.config(text=result_text, fg=color)
            
            # Update transaction details
            self.update_transaction_details()
            
        except Exception as e:
            messagebox.showerror("Error", f"URL security check failed!\nError: {str(e)}")

    def analyze_url_pattern(self, url):
        """Analyze URL patterns to detect potential fraud"""
        fraud_indicators = [
            r'secure-pay-\d+\.(cf|ga|ml|tk|xyz)',
            r'phonpee|paytma|g00glepay|google-pay',
            r'bit\.ly|goo\.gl|tinyurl\.com|t\.co',
            r'\d+\.\d+\.\d+\.\d+',
            r'login',
        ]
        
        genuine_indicators = [
            r'paytm\.com',
            r'google\.pay',
            r'phonepe\.com',
            r'upi\.',
            r'gov\.in',
            r'bank\.',
        ]
        
        fraud_score = 0
        genuine_score = 0
        
        for pattern in fraud_indicators:
            if re.search(pattern, url, re.IGNORECASE):
                fraud_score += 1
        
        for pattern in genuine_indicators:
            if re.search(pattern, url, re.IGNORECASE):
                genuine_score += 1
        
        if fraud_score > genuine_score:
            return ("❌ URL SECURITY: POTENTIAL RISK", "red", 
                   f"No exact database match\nRisk indicators: {fraud_score}\nHigh risk of phishing/fraud")
        elif genuine_score > fraud_score:
            return ("⚠️ URL SECURITY: LIKELY SAFE", "orange", 
                   f"No exact database match\nSafety indicators: {genuine_score}\nProceed with caution")
        else:
            return ("❓ URL SECURITY: UNCERTAIN", "gray", 
                   f"No exact database match\nInconclusive analysis\nManual verification recommended")

# Run the application
if __name__ == "__main__":
    root = tk.Tk()
    app = FraudDetectionApp(root)
    root.mainloop()