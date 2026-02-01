from flask import Flask, render_template, request, redirect, url_for, make_response
from models import db, Borrower, Loan, Capital, Payment
from datetime import datetime
import csv
from io import StringIO
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
db.init_app(app)

# ... (rest of your imports and app setup)

# Global flag to ensure DB creation happens only once
db_created = False

@app.before_request
def create_tables():
    global db_created
    if not db_created:
        with app.app_context():
            db.create_all()
        db_created = True


@app.route('/export_loans_csv')
def export_loans_csv():
    loans = Loan.query.join(Borrower).all()
    
    # Create CSV in memory
    output = StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['First Name', 'Last Name', 'Contact No', 'Email Address', 'Loan Amount', 'Interest Rate', 'Loan Date', 'Loan Duration', 'Payment Terms', 'Accrued Interest', 'Installment Amount', 'Total Payable', 'Notes'])
    
    # Write data
    for loan in loans:
        writer.writerow([
            loan.borrower.first_name,
            loan.borrower.last_name,
            loan.borrower.contact_no,
            loan.borrower.email_add,
            f"{loan.loan_amount:.2f}",
            f"{loan.interest_rate:.2f}",
            loan.loan_date,
            f"{loan.loan_duration:.2f}",
            loan.payment_terms,
            f"{loan.accrued_interest:.2f}",
            f"{loan.installment_amount:.2f}",
            f"{loan.total_payable:.2f}",
            loan.notes or ''
        ])
    
    # Prepare response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = 'attachment; filename=loan_summary.csv'
    response.headers['Content-Type'] = 'text/csv'
    return response

# ... (rest of your app.py)

@app.route('/')
def home():
    loans = Loan.query.join(Borrower).all()
    capitals = Capital.query.all()
    
    total_loans_sum = sum(loan.loan_amount for loan in loans) if loans else 0
    total_capitals_sum = sum(capital.capital for capital in capitals) if capitals else 0
    
    # Calculate total payments
    all_payments = Payment.query.all()
    total_payments_sum = sum(payment.payment_amount for payment in all_payments) if all_payments else 0
    
    # Net outstanding loans (loans minus payments)
    net_outstanding_loans = total_loans_sum - total_payments_sum
    
    # Remaining capital (capitals minus net outstanding loans)
    remaining_capital = total_capitals_sum - net_outstanding_loans
    
    # Per-loan payments for modal
    payments = {}
    for loan in loans:
        loan_payments = Payment.query.filter_by(loan_id=loan.loan_id).all()
        total_paid = sum(p.payment_amount for p in loan_payments)
        months_paid = total_paid // loan.installment_amount if loan.installment_amount > 0 else 0
        payments[loan.loan_id] = {'total_paid': total_paid, 'months_paid': months_paid}
    
    return render_template('home.html', loans=loans, capitals=capitals, total_loans_sum=total_loans_sum, total_capitals_sum=total_capitals_sum, total_payments_sum=total_payments_sum, net_outstanding_loans=net_outstanding_loans, remaining_capital=remaining_capital, payments=payments)
@app.route('/input_loan', methods=['GET', 'POST'])
def input_loan():
    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        contact_no = request.form['contact_no']
        email_add = request.form['email_add']
        
        # Check if borrower exists (exact match)
        borrower = Borrower.query.filter_by(
            first_name=first_name,
            last_name=last_name,
            contact_no=contact_no,
            email_add=email_add
        ).first()
        if not borrower:
            borrower = Borrower(
                first_name=first_name,
                last_name=last_name,
                contact_no=contact_no,
                email_add=email_add
            )
            db.session.add(borrower)
            db.session.commit()  # Commit borrower first
        
        # Save loan
        loan_amount = float(request.form['loan_amount'])
        interest_rate = float(request.form['interest_rate'])
        loan_date = datetime.strptime(request.form['loan_date'], '%Y-%m-%d').date()
        loan_duration = float(request.form['loan_duration'])
        payment_terms = request.form['payment_terms']
        notes = request.form.get('notes', '')
        
        accrued_interest, installment_amount, total_payable, loan_end_date = Loan.calculate_fields(
            loan_amount, interest_rate, loan_duration, payment_terms, loan_date
        )
        
        loan = Loan(
            borrower_id=borrower.borrower_id,
            loan_amount=loan_amount,
            interest_rate=interest_rate,
            loan_date=loan_date,
            loan_duration=loan_duration,
            payment_terms=payment_terms,
            accrued_interest=accrued_interest,
            installment_amount=installment_amount,
            total_payable=total_payable,
            notes=notes,
            loan_end_date=loan_end_date
        )
        db.session.add(loan)
        db.session.commit()
        
        return redirect(url_for('home'))
    return render_template('input_loan.html')

@app.route('/delete_loan/<int:loan_id>', methods=['POST'])
def delete_loan(loan_id):
    loan = Loan.query.get_or_404(loan_id)
    # Delete associated payments first
    Payment.query.filter_by(loan_id=loan_id).delete()
    db.session.delete(loan)
    db.session.commit()
    return redirect(url_for('home'))

@app.route('/loan_summary/<int:loan_id>')
def loan_summary(loan_id):
    loan = Loan.query.get_or_404(loan_id)
    borrower = loan.borrower
    return render_template('loan_summary.html', loan=loan, borrower=borrower)

@app.route('/input_capital', methods=['GET', 'POST'])
def input_capital():
    if request.method == 'POST':
        first_name = request.form['first_name'].title()
        last_name = request.form['last_name'].title()
        capital = float(request.form['capital'])
        capital_date = datetime.strptime(request.form['capital_date'], '%Y-%m-%d').date()
        
        capital_entry = Capital(first_name=first_name, last_name=last_name, capital=capital, capital_date=capital_date)
        db.session.add(capital_entry)
        db.session.commit()
        
        return redirect(url_for('home'))
    return render_template('input_capital.html')

@app.route('/input_payment', methods=['GET', 'POST'])
def input_payment():
    loans = Loan.query.join(Borrower).all()
    if request.method == 'POST':
        loan_id = int(request.form['loan_id'])
        payment_amount = float(request.form['payment_amount'])
        payment_date = datetime.strptime(request.form['payment_date'], '%Y-%m-%d').date()
        notes = request.form.get('notes', '')
        
        payment = Payment(loan_id=loan_id, payment_amount=payment_amount, payment_date=payment_date, notes=notes)
        db.session.add(payment)
        db.session.commit()
        
        return redirect(url_for('home'))
    return render_template('input_payment.html', loans=loans)

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)
    
    