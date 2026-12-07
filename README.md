# HeartSense – Heart Disease Risk Prediction Web App

A Flask web app that predicts heart disease risk from 13 clinical features using a machine learning ensemble, with user and admin dashboards, prediction history and downloadable PDF risk reports.

> **Disclaimer:** This is an educational project. It is not a medical device and must not be used for diagnosis or treatment decisions.

## Features
- Risk prediction with a probability score (soft-voting ensemble of Gradient Boosting, Random Forest and Logistic Regression)
- Pipeline for missing data: KNN imputation and scaling for numeric features, most-frequent imputation and one-hot encoding for categorical features
- Role-based access: users see their own predictions; admins see, edit and delete all predictions
- Password hashing and password reset by email
- PDF risk report for each prediction
- Power BI dashboard used to analyse risk factors (age group, chest pain type, fasting blood sugar and more)

## Model results
Trained on the UCI Heart Disease dataset (920 records, 13 input features, binary target) with a stratified 80/20 train-test split.

| Metric (held-out test set) | Result |
|---|---|
| Accuracy | 88% |
| Recall (disease class) | 93% |

## Tech stack
Python, scikit-learn, Pandas, NumPy, Flask, MySQL, ReportLab, Power BI

## Run it locally
Requires Python 3.10–3.12 and MySQL 8.

```bash
git clone https://github.com/Smit0937/HeartSense.git
cd HeartSense
python -m venv .venv
.venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

1. Create the database tables: `mysql -u root -p < schema.sql`
2. Create a file named `.env` in the project folder:
   ```
   SECRET_KEY=any-long-random-text
   DB_PASSWORD=your-mysql-password
   MAIL_USERNAME=your-email@gmail.com
   MAIL_PASSWORD=your-gmail-app-password
   ```
3. Start the app: `python app.py` and open http://127.0.0.1:5000
4. Sign up, then make your account an admin in MySQL:
   `UPDATE users SET role='admin' WHERE email='your-email@gmail.com';`

To retrain the model: `python train_model.py`

## Dataset
UCI Machine Learning Repository – Heart Disease dataset (Janosi, Steinbrunn, Pfisterer, Detrano).
