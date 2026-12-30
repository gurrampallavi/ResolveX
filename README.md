# ResolveX - Customer Complaint & Ticket Management System

## Project Overview

ResolveX is a full-stack web application that helps customers
submit complaints, track their status, communicate with support
agents, and receive updates throughout the resolution process.

The system provides dedicated interfaces for customers,
support agents, and administrators.

## Live Demo

https://resolvex-production-5f683854.up.railway.app/

Demo availability depends on the Railway hosting plan.

## Key Features

### Customer Module

- User registration, login and logout
- Email-based password reset
- Complaint submission with unique ticket ID
- Complaint status tracking
- File attachments
- Customer dashboard
- Support chat
- Notifications
- Refund and replacement requests
- Complaint feedback and ratings
- Light and dark mode

### Support Agent Module

- Dedicated agent dashboard
- Automatic complaint assignment
- Assigned ticket management
- Complaint status updates
- Customer communication through ticket chat
- SLA tracking

### Admin Module

- User and complaint management
- Support agent management
- Refund and replacement request management
- Complaint monitoring
- Administrative analytics

### Additional Features

- Shopora demo shopping module
- Order-linked complaints
- Ticket activity timeline
- Duplicate form submission prevention
- Role-based access control
- Custom error pages
- Transactional email notifications

## Technologies Used

| Technology | Purpose |
|------------|---------|
| Python | Backend programming |
| Django | Web application framework |
| HTML5 | Web page structure |
| CSS3 | Styling and responsive design |
| JavaScript | Frontend interactivity |
| MySQL | Production database |
| Brevo API | Transactional emails |
| Gunicorn | Application server |
| Git & GitHub | Version control |
| Railway | Cloud deployment |

## System Workflow

1. Customer registers and logs in.
2. Customer submits a complaint.
3. The system generates a unique ticket ID.
4. The complaint is assigned to a support agent.
5. The agent reviews and updates the complaint status.
6. The customer tracks progress and receives updates.
7. The customer can communicate with the assigned agent.
8. The administrator manages complaints and refund requests.
9. The customer can provide feedback after resolution.

## Ticket Lifecycle

Open → In Progress → Resolved → Closed

## Local Installation

Clone the repository:

```bash
git clone https://github.com/gurrampallavi/ResolveX.git
cd ResolveX
```

Create a virtual environment on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the environment variables required by the Django
settings, including database and email configuration.

Apply database migrations:

```bash
python manage.py migrate
```

Create an administrator account:

```bash
python manage.py createsuperuser
```

Start the development server:

```bash
python manage.py runserver
```

Open in your browser:

http://127.0.0.1:8000/

## Testing

Run automated tests:

```bash
python manage.py test
```

Verified on December 29, 2026:

- 10 automated tests passed
- 4 basic access-control checks passed
- Customer-agent chat tested on the live website
- Demo refund approval workflow verified
- Duplicate complaint submission protection tested
- Email notifications successfully delivered
- Database records retained after redeployment

## Deployment

ResolveX is deployed on Railway using Django, Gunicorn
and MySQL, with GitHub-based deployment.

## Security

- Django authentication
- Role-based authorization
- CSRF protection
- Restricted ticket and chat access
- Environment-based secret configuration
- Database backup

Never commit passwords, API keys, environment files
or database backups to GitHub.

## Current Limitations

- Refund approval demonstrates request management,
  not actual payment processing.
- Chat supports stored messages and manual refresh.
- Full security auditing and backup restoration testing
  remain pending.

## Future Enhancements

- Real-time chat using WebSockets
- AI-based complaint classification
- Automated ticket prioritization
- Payment gateway integration
- Mobile application
- Advanced reporting and analytics

## Project Status

Core development completed, deployed and demo-tested.

## Conclusion

ResolveX demonstrates practical full-stack web development,
database management, authentication, customer support
workflows, email integration, testing and cloud deployment.