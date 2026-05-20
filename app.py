import pandas as pd
from flask import Flask, render_template, request, redirect, flash, abort
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'mitsumi_secret_key' 
FILE_PATH = 'tickets.xlsx'

def ensure_file_exists():
    if not os.path.exists(FILE_PATH):
        df = pd.DataFrame(columns=['TicketID', 'Requester', 'Subject', 'Description', 'Priority', 'Status', 'CreatedDate', 'UpdatedDate'])
        df.to_excel(FILE_PATH, index=False)

def load_tickets():
    ensure_file_exists()
    try:
        df = pd.read_excel(FILE_PATH)
        if df.empty:
            return df
        df = df.fillna('')
        return df
    except:
        return pd.DataFrame(columns=['TicketID', 'Requester', 'Subject', 'Description', 'Priority', 'Status', 'CreatedDate', 'UpdatedDate'])

def save_tickets(df):
    df.to_excel(FILE_PATH, index=False)

def create_new_ticket():
    df = load_tickets()
    new_ticket = {
        'TicketID': len(df) + 1,
        'Requester': request.form['requester'],
        'Subject': request.form['subject'],
        'Description': request.form.get('description', ''),
        'Priority': request.form['priority'],
        'Status': 'Open',
        'CreatedDate': datetime.now().strftime('%Y-%m-%d %H:%M'),
        'UpdatedDate': datetime.now().strftime('%Y-%m-%d %H:%M')
    }
    df = pd.concat([df, pd.DataFrame([new_ticket])], ignore_index=True)
    save_tickets(df)
    flash("Ticket successfully submitted!")

@app.route('/', methods=['GET', 'POST'])
def user_portal():
    if request.method == 'POST':
        create_new_ticket()
        return redirect('/')
    
    df = load_tickets()
    
    search = request.args.get('search', '').lower()
    status_filter = request.args.get('status', '')
    priority_filter = request.args.get('priority', '')
    
    if search:
        df = df[
            df['TicketID'].astype(str).str.contains(search, case=False) |
            df['Requester'].astype(str).str.contains(search, case=False) |
            df['Subject'].astype(str).str.contains(search, case=False)
        ]
    
    if status_filter:
        df = df[df['Status'] == status_filter]
    
    if priority_filter:
        df = df[df['Priority'] == priority_filter]
    
    tickets = df.to_dict('records')
    return render_template('user_portal.html', tickets=df.to_dict('records'))

@app.route('/admin', methods=['GET', 'POST'])
def admin_dashboard():
    if request.args.get('key') != 'secret123':
        return "Unauthorized Access", 403
    
    if request.method == 'POST':
        create_new_ticket()
        return redirect('/admin?key=secret123') # Admin stays on admin page
        
    df = load_tickets()
    return render_template('index.html', tickets=load_tickets().to_dict('records'))


@app.route('/ticket/<int:ticket_id>')
def view_ticket(ticket_id):
    df = load_tickets()
    ticket = df[df['TicketID'] == ticket_id]
    if ticket.empty:
        flash("Ticket not found!")
        return redirect('/')
    return render_template('ticket_detail.html', ticket=ticket.iloc[0].to_dict())

@app.route('/update-ticket/<int:ticket_id>', methods=['POST'])
def update_ticket(ticket_id):
    df = load_tickets()
    
    if ticket_id not in df['TicketID'].values:
        flash("Ticket not found!")
        return redirect('/')
    
    df.loc[df['TicketID'] == ticket_id, 'Status'] = request.form['status']
    df.loc[df['TicketID'] == ticket_id, 'Priority'] = request.form['priority']
    df.loc[df['TicketID'] == ticket_id, 'Description'] = request.form['description']
    df.loc[df['TicketID'] == ticket_id, 'UpdatedDate'] = datetime.now().strftime('%Y-%m-%d %H:%M')
    
    save_tickets(df)
    flash("Ticket updated successfully!")
    return redirect('/admin?key=secret123')

@app.route('/delete-ticket/<int:ticket_id>', methods=['POST'])
def delete_ticket(ticket_id):
    df = load_tickets()
    
    if ticket_id not in df['TicketID'].values:
        flash("Ticket not found!")
        return redirect('/')
    
    df = df[df['TicketID'] != ticket_id]
    save_tickets(df)
    flash("Ticket deleted successfully!")
    return redirect('/admin?key=secret123')

if __name__ == '__main__':
    app.run(port=5001, debug=True)