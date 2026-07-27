import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import pickle
import matplotlib.pyplot as plt

# ********* Data Reading *********

print("=== DATA READING ===")
df = pd.read_csv('upi_fraud_dataset.csv')
print("\nFirst 10 rows of the dataset:")
print(df.head(10))

# ********* Data Preprocessing *********

print("\n=== DATA PREPROCESSING ===")

# Check for missing values
print("Missing values per column:")
print(df.isnull().sum())

# Drop duplicates
duplicates_before = df.duplicated().sum()
print(f"Number of duplicate rows (before): {duplicates_before}")
df = df.drop_duplicates()
duplicates_after = df.duplicated().sum()
print(f"Number of duplicate rows (after): {duplicates_after}")

# Drop only unnecessary columns, keep UPI number and all relevant features
print("\n=== SELECTING FEATURES ===")
columns_to_drop = ['Id', 'trans_hour', 'trans_day', 'trans_month', 'trans_year', 'category']
for col in columns_to_drop:
    if col in df.columns:
        df = df.drop(col, axis=1)

print(f"Final dataset shape: {df.shape}")
print(f"Columns: {list(df.columns)}")

# Check class distribution
print("\nClass distribution:")
print(df['fraud_risk'].value_counts())
print(f"Fraud percentage: {(df['fraud_risk'].sum() / len(df)) * 100:.2f}%")

# Convert UPI number to numeric (extract numerical part)
print("\n=== PROCESSING UPI NUMBERS ===")
df['upi_number'] = df['upi_number'].astype(str).str.extract('(\d+)').astype(float)

print("Sample UPI numbers after processing:")
print(df['upi_number'].head())

# ********* Create Exact Match Model *********

print("\n=== CREATING EXACT MATCH MODEL ===")

# Store the original dataset for exact matching
original_dataset = df.copy()

# ********* Data Splitting *********

print("\n=== DATA SPLITTING ===")
X = df.drop('fraud_risk', axis=1)
y = df['fraud_risk']

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"Training set shape: {X_train.shape}")
print(f"Test set shape: {X_test.shape}")
print(f"Training fraud rate: {(y_train.sum() / len(y_train)) * 100:.2f}%")
print(f"Test fraud rate: {(y_test.sum() / len(y_test)) * 100:.2f}%")

print("\nFeatures used for training:")
for i, col in enumerate(X.columns, 1):
    print(f"{i}. {col}")

# ********* Model Training *********

print("\n=== MODEL TRAINING ===")

print("============ RANDOM FOREST =============")
rf_model = RandomForestClassifier(n_estimators=100, random_state=42)
rf_model.fit(X_train, y_train)

y_pred_rf = rf_model.predict(X_test)
accuracy_rf = accuracy_score(y_test, y_pred_rf)
print(f"Random Forest Accuracy: {accuracy_rf:.4f} ({accuracy_rf*100:.2f}%)")

print("\nClassification Report - Random Forest:")
print(classification_report(y_test, y_pred_rf))

print("========= GRADIENT BOOSTING ===========")
gb_model = GradientBoostingClassifier(
    n_estimators=200,          
    learning_rate=0.1,         
    max_depth=4,                
    min_samples_split=20,       
    min_samples_leaf=10,         
    subsample=0.8,              
    random_state=42
)

gb_model.fit(X_train, y_train)

y_pred_gb = gb_model.predict(X_test)
accuracy_gb = accuracy_score(y_test, y_pred_gb)
print(f"Gradient Boosting Accuracy: {accuracy_gb:.4f} ({accuracy_gb*100:.2f}%)")

print("\nClassification Report - Gradient Boosting:")
print(classification_report(y_test, y_pred_gb))

# ********* Enhanced Exact Matching Logic *********

print("\n=== ENHANCED EXACT MATCHING LOGIC ===")

def enhanced_exact_match_prediction(input_data, dataset):
    """
    Enhanced exact matching that returns the actual fraud_risk from dataset
    """
    # Convert input to same format as dataset
    input_series = pd.Series(input_data)
    
    # Check for exact match in the dataset
    for idx, row in dataset.iterrows():
        # Compare all values
        match = True
        for col in input_series.index:
            if col in row.index and row[col] != input_series[col]:
                match = False
                break
        
        if match:
            return {
                'match_found': True,
                'fraud_risk': row['fraud_risk'],
                'dataset_index': idx
            }
    
    return {'match_found': False}

# Test with genuine samples from dataset
print("\n=== TESTING WITH GENUINE VALUES FROM DATASET ===")
genuine_samples = original_dataset[original_dataset['fraud_risk'] == 0].head(2)

for i, (idx, row) in enumerate(genuine_samples.iterrows()):
    input_data = row.drop('fraud_risk').to_dict()
    
    match_result = enhanced_exact_match_prediction(input_data, original_dataset)
    
    if match_result['match_found']:
        status = "GENUINE" if match_result['fraud_risk'] == 0 else "FRAUDULENT"
        print(f"Genuine Sample {i+1}: Predicted={status}, DatasetIndex={match_result['dataset_index']}")

# Test with fraudulent samples from dataset
print("\n=== TESTING WITH FRAUDULENT VALUES FROM DATASET ===")
fraud_samples = original_dataset[original_dataset['fraud_risk'] == 1].head(2)

for i, (idx, row) in enumerate(fraud_samples.iterrows()):
    input_data = row.drop('fraud_risk').to_dict()
    
    match_result = enhanced_exact_match_prediction(input_data, original_dataset)
    
    if match_result['match_found']:
        status = "GENUINE" if match_result['fraud_risk'] == 0 else "FRAUDULENT"
        print(f"Fraud Sample {i+1}: Predicted={status}, DatasetIndex={match_result['dataset_index']}")

# Test with fake data (should use model prediction)
print("\n=== TESTING WITH FAKE VALUES (SHOULD USE MODEL) ===")
fake_data = {
    'upi_number': 9999999999,  # Not in dataset
    'age': 100,                # Unlikely age
    'trans_amount': 9999.99,   # Unusual amount
    'state': 99,               # Invalid state
    'zip': 99999               # Invalid zip
}

match_result = enhanced_exact_match_prediction(fake_data, original_dataset)
if match_result['match_found']:
    status = "GENUINE" if match_result['fraud_risk'] == 0 else "FRAUDULENT"
    print(f"Fake Data: Predicted={status} (EXACT MATCH)")
else:
    print(f"Fake Data: No exact match - will use model prediction")

# ********* Visualization *********

print("===== Plots for comparison =====")

plt.figure(figsize=(12, 5))

# Accuracy comparison
plt.subplot(1, 2, 1)
algorithms = ['Random Forest', 'Gradient Boosting']
accuracies = [accuracy_rf, accuracy_gb]
colors = ['purple', 'pink']
bars = plt.bar(algorithms, accuracies, color=colors, edgecolor='black', alpha=0.7)
plt.title('Algorithm Accuracy Comparison', fontsize=14, fontweight='bold')
plt.ylabel('Accuracy Score', fontsize=12)
plt.ylim(0, 1)
for bar, accuracy in zip(bars, accuracies):
    plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01, 
             f'{accuracy:.3f}', ha='center', va='bottom', fontweight='bold')
plt.grid(axis='y', alpha=0.3)

# Feature importance
plt.subplot(1, 2, 2)
feature_importance = gb_model.feature_importances_
features = X.columns
plt.barh(features, feature_importance, color='lightblue', edgecolor='black')
plt.title('Feature Importance - Gradient Boosting', fontsize=14, fontweight='bold')
plt.xlabel('Importance', fontsize=12)

plt.tight_layout()
plt.show()

# ********* Save Model and Dataset *********

print("\n====== Saving the model and dataset ======")
with open('gradient_boosting_model.pkl', 'wb') as file:
    pickle.dump(gb_model, file)
print("Gradient Boosting model saved successfully as 'gradient_boosting_model.pkl'")

# Save the original dataset for exact matching
with open('original_dataset.pkl', 'wb') as file:
    pickle.dump(original_dataset, file)
print("Original dataset saved for exact matching")

# Save feature names for later use
feature_info = {
    'feature_names': list(X.columns),
    'feature_dtypes': {col: str(X[col].dtype) for col in X.columns},
    'exact_match_enabled': True
}

with open('feature_info.pkl', 'wb') as file:
    pickle.dump(feature_info, file)
print("Feature information saved successfully")

print("\n=== TRAINING COMPLETED ===")
print(f"Final model can predict using features: {list(X.columns)}")
print("ENHANCED EXACT MATCHING ENABLED:")
print("- If exact match found in dataset: Use dataset's fraud_risk (0=GENUINE, 1=FRAUD)")
print("- If no exact match: Use model prediction")