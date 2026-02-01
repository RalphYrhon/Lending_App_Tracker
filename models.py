from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta

db = SQLAlchemy()

class Borrower(db.Model):
    __tablename__ = 'borrowers_details'
    borrower_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    contact_no = db.Column(db.String(50), nullable=False)
    email_add = db.Column(db.String(50), nullable=False)
    loans = db.relationship('Loan', backref='borrower', lazy=True)

class Loan(db.Model):
    __tablename__ = 'loan_details'
    loan_id = db.Column(db.Integer, primary_key=True)
    borrower_id = db.Column(db.Integer, db.ForeignKey('borrowers_details.borrower_id'), nullable=False)
    loan_amount = db.Column(db.Numeric(12, 2), nullable=False)
    interest_rate = db.Column(db.Numeric(5, 2), nullable=False)
    loan_date = db.Column(db.Date, nullable=False)
    loan_duration = db.Column(db.Numeric(5, 2), nullable=False)
    payment_terms = db.Column(db.String(50), nullable=False)
    accrued_interest = db.Column(db.Numeric(12, 2))
    installment_amount = db.Column(db.Numeric(12, 2))
    total_payable = db.Column(db.Numeric(12, 2))
    notes = db.Column(db.String(200))
    loan_end_date = db.Column(db.Date, nullable=False)

    @staticmethod
    def calculate_fields(loan_amount, interest_rate, loan_duration, payment_terms, loan_date):
        accrued_interest = (interest_rate / 100) * loan_amount * loan_duration
        if payment_terms.lower() == 'monthly':
            installment_amount = (accrued_interest + loan_amount) / loan_duration
        elif payment_terms.lower() == 'every cutoff':
            installment_amount = (accrued_interest + loan_amount) / (loan_duration * 2)
        else:
            installment_amount = 0  # Default
        total_payable = loan_amount + accrued_interest
        loan_end_date = loan_date + timedelta(days=int(loan_duration * 30))  # Approx. months to days
        return accrued_interest, installment_amount, total_payable, loan_end_date

class Capital(db.Model):
    __tablename__ = 'capital_details'
    capital_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    capital = db.Column(db.Numeric(12, 2), nullable=False)
    capital_date = db.Column(db.Date, nullable=False)
    
class Payment(db.Model):
    __tablename__ = 'payment_details'
    payment_id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey('loan_details.loan_id'), nullable=False)
    payment_amount = db.Column(db.Numeric(12, 2), nullable=False)
    payment_date = db.Column(db.Date, nullable=False)
    notes = db.Column(db.String(200))
    loan = db.relationship('Loan', backref='payments')