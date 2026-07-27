import pandas as pd
import numpy as np
import random
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import pickle
import urllib.parse
import re

def generate_synthetic_url_dataset(upi_df, num_samples=2000):
    """Generate synthetic URL dataset matching UPI fraud patterns"""
    print("Generating synthetic URL dataset...")
    
    url_data = []    
    domains_legit = ['paytm', 'phonepe', 'googlepay', 'amazonpay', 'yono', 'icici', 'hdfc', 'axis', 'sbi', 'kotak']
    domains_fraud = ['paytmn', 'phonepee', 'gpay', 'amazon-pay', 'yono-sbi', 'icici-bank', 'hdfc-bank', 'axis-bank', 'sbi-online', 'kotak-mahindra']
    
    tlds_legit = ['.com', '.in', '.co.in', '.org']
    tlds_fraud = ['.tk', '.ml', '.ga', '.cf', '.xyz', '.top', '.club']
    
    protocols = ['https://', 'http://']
    path_components = ['pay', 'payment', 'transfer', 'upi', 'bank', 'secure', 'verify', 'confirm']
    params = ['ref', 'id', 'token', 'session', 'txn']
    
    for idx, row in upi_df.iterrows():
        fraud_risk = row['fraud_risk']
        
        if fraud_risk == 0:  # Genuine
            domain = random.choice(domains_legit)
            tld = random.choice(tlds_legit)
            protocol = 'https://'
            has_ssl = 1
        else:  # Fraud
            domain = random.choice(domains_fraud)
            tld = random.choice(tlds_fraud)
            protocol = random.choice(protocols)
            has_ssl = 1 if protocol == 'https://' else 0
        
        path = '/'.join(random.sample(path_components, random.randint(1, 3)))
        param_str = '&'.join([f"{p}={random.randint(1000,9999)}" for p in random.sample(params, random.randint(1, 3))])
        full_url = f"{protocol}{domain}{tld}/{path}?{param_str}"
        
        url_data.append({
            'upi_number': row['upi_number'],
            'url': full_url,
            'url_length': len(full_url),
            'has_ssl': has_ssl,
            'has_ip_address': 1 if random.random() < 0.1 and fraud_risk == 1 else 0,
            'special_char_count': len([c for c in full_url if c in ['@', '#', '$', '%', '&', '*']]),
            'digit_count': len([c for c in full_url if c.isdigit()]),
            'domain_age_days': random.randint(365, 3650) if fraud_risk == 0 else random.randint(1, 30),
            'is_shortened': 1 if len(full_url) < 30 and fraud_risk == 1 else 0,
            'suspicious_tld': 1 if tld in tlds_fraud else 0,
            'fraud_risk': fraud_risk
        })
    
    # Add extra samples if needed
    while len(url_data) < num_samples:
        fraud_risk = random.choices([0, 1], weights=[0.7, 0.3])[0]
        
        if fraud_risk == 0:
            domain = random.choice(domains_legit)
            tld = random.choice(tlds_legit)
            protocol = 'https://'
            has_ssl = 1
        else:
            domain = random.choice(domains_fraud)
            tld = random.choice(tlds_fraud)
            protocol = random.choice(protocols)
            has_ssl = 1 if protocol == 'https://' else 0
        
        path = '/'.join(random.sample(path_components, random.randint(1, 3)))
        param_str = '&'.join([f"{p}={random.randint(1000,9999)}" for p in random.sample(params, random.randint(1, 3))])
        full_url = f"{protocol}{domain}{tld}/{path}?{param_str}"
        
        url_data.append({
            'upi_number': f"99{random.randint(10000000, 99999999)}",
            'url': full_url,
            'url_length': len(full_url),
            'has_ssl': has_ssl,
            'has_ip_address': 1 if random.random() < 0.05 and fraud_risk == 1 else 0,
            'special_char_count': len([c for c in full_url if c in ['@', '#', '$', '%', '&', '*']]),
            'digit_count': len([c for c in full_url if c.isdigit()]),
            'domain_age_days': random.randint(365, 3650) if fraud_risk == 0 else random.randint(1, 30),
            'is_shortened': 1 if len(full_url) < 30 and fraud_risk == 1 else 0,
            'suspicious_tld': 1 if tld in tlds_fraud else 0,
            'fraud_risk': fraud_risk
        })
    
    url_df = pd.DataFrame(url_data)
    print(f"Generated {len(url_df)} URL samples")
    print(f"Fraud distribution: {url_df['fraud_risk'].value_counts()}")
    
    return url_df

def train_url_model(url_df):
    """Train URL prediction model"""
    print("\nTraining URL prediction model...")
    
    # Features for URL prediction
    url_features = ['url_length', 'has_ssl', 'has_ip_address', 'special_char_count', 
                   'digit_count', 'domain_age_days', 'is_shortened', 'suspicious_tld']
    
    X_url = url_df[url_features]
    y_url = url_df['fraud_risk']
    
    # Split data
    X_train_url, X_test_url, y_train_url, y_test_url = train_test_split(
        X_url, y_url, test_size=0.2, random_state=42, stratify=y_url
    )
    
    # Train URL model
    url_model = GradientBoostingClassifier(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        random_state=42
    )
    
    url_model.fit(X_train_url, y_train_url)
    
    # Evaluate
    y_pred_url = url_model.predict(X_test_url)
    url_accuracy = accuracy_score(y_test_url, y_pred_url)
    print(f"URL Model Accuracy: {url_accuracy:.4f}")
    print("\nURL Classification Report:")
    print(classification_report(y_test_url, y_pred_url))
    
    return url_model

def main():
    """Main setup function"""
    print("=== UPI Fraud Detection System Setup ===\n")
    
    try:
        # Load your existing UPI dataset
        print("1. Loading UPI dataset...")
        upi_df = pd.read_csv('upi_fraud_dataset.csv')
        print(f"   Loaded {len(upi_df)} UPI records")
        
        # Generate synthetic URL dataset
        print("\n2. Generating URL dataset...")
        url_dataset = generate_synthetic_url_dataset(upi_df)
        url_dataset.to_csv('synthetic_url_dataset.csv', index=False)
        print("   ✅ URL dataset saved as 'synthetic_url_dataset.csv'")
        
        # Train URL model
        print("\n3. Training URL model...")
        url_model = train_url_model(url_dataset)
        
        # Save URL model
        with open('url_gradient_boosting_model.pkl', 'wb') as f:
            pickle.dump(url_model, f)
        print("   ✅ URL model saved as 'url_gradient_boosting_model.pkl'")
        
        print("\n" + "="*50)
        print("🎉 SETUP COMPLETED SUCCESSFULLY!")
        print("="*50)
        print("\nYou can now run the main application with URL prediction capabilities.")
        print("Files created:")
        print("  - synthetic_url_dataset.csv")
        print("  - url_gradient_boosting_model.pkl")
        
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        print("Please make sure 'upi_fraud_dataset.csv' exists in the same directory.")

if __name__ == "__main__":
    main()