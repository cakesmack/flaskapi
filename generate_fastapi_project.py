#!/usr/bin/env python3
"""
FastAPI Project Generator with Authentication and Modern UI
Creates a complete, production-ready FastAPI application with:
- JWT authentication
- SQLAlchemy ORM (SQLite or PostgreSQL)
- Modern Apple-inspired UI
- Complete project structure
"""

import os
import sys
from pathlib import Path


def get_user_input():
    """Get project configuration from user"""
    print("\n🚀 FastAPI Project Generator with Authentication\n")
    print("=" * 60)

    project_name = input("\n📦 Project name: ").strip()
    if not project_name:
        print("❌ Project name cannot be empty!")
        sys.exit(1)

    # Sanitize project name
    project_name = project_name.lower().replace(" ", "_").replace("-", "_")

    print("\n💾 Database options:")
    print("  1. SQLite (default, easy setup)")
    print("  2. PostgreSQL (production-ready)")
    db_choice = input("\nChoose database [1]: ").strip() or "1"
    db_type = "postgresql" if db_choice == "2" else "sqlite"

    output_dir = input("\n📂 Output directory [current directory]: ").strip() or "."

    print("\n" + "=" * 60)
    print(f"✅ Project name: {project_name}")
    print(f"✅ Database: {db_type.upper()}")
    print(f"✅ Output directory: {output_dir}")
    print("=" * 60)

    confirm = input("\nProceed? [Y/n]: ").strip().lower()
    if confirm and confirm != 'y':
        print("❌ Cancelled")
        sys.exit(0)

    return project_name, db_type, output_dir


def create_directory_structure(base_path):
    """Create the project directory structure"""
    directories = [
        "app",
        "app/routes",
        "static",
        "static/css",
        "templates",
    ]

    for directory in directories:
        Path(base_path / directory).mkdir(parents=True, exist_ok=True)


def get_main_py():
    """Generate main.py content"""
    return '''"""
FastAPI Application Entry Point
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.database import engine, Base
from app.routes import auth, users

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="FastAPI Auth App",
    description="FastAPI application with authentication and modern UI",
    version="1.0.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "FastAPI Auth Application",
        "docs": "/docs",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
'''


def get_config_py(db_type):
    """Generate config.py content"""
    if db_type == "postgresql":
        db_url_example = "postgresql://user:password@localhost/dbname"
        db_url_default = "postgresql://postgres:postgres@localhost/fastapi_auth"
    else:
        db_url_example = "sqlite:///./app.db"
        db_url_default = "sqlite:///./app.db"

    return f'''"""
Application Configuration
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # Application
    APP_NAME: str = "FastAPI Auth App"
    DEBUG: bool = False

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-this-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "{db_url_default}")

    # CORS
    ALLOWED_ORIGINS: list = ["http://localhost:3000", "http://localhost:8000"]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
'''


def get_database_py():
    """Generate database.py content"""
    return '''"""
Database Configuration and Session Management
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

# Create SQLAlchemy engine
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()


def get_db():
    """
    Dependency function to get database session
    Yields a database session and ensures it's closed after use
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''


def get_models_py():
    """Generate models.py content"""
    return '''"""
SQLAlchemy Database Models
"""
from sqlalchemy import Boolean, Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    """User model for authentication"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<User {self.email}>"
'''


def get_schemas_py():
    """Generate schemas.py content"""
    return '''"""
Pydantic Schemas for Request/Response Validation
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """Base user schema"""
    email: EmailStr


class UserCreate(UserBase):
    """Schema for creating a new user"""
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters")


class UserResponse(UserBase):
    """Schema for user response"""
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    """Schema for JWT token response"""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Schema for token payload data"""
    email: Optional[str] = None


class LoginRequest(BaseModel):
    """Schema for login request"""
    email: EmailStr
    password: str
'''


def get_auth_py():
    """Generate auth.py content"""
    return '''"""
Authentication Utilities
JWT token creation/verification and password hashing
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token

    Args:
        data: Dictionary containing claims to encode
        expires_delta: Optional expiration time delta

    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    return encoded_jwt


def verify_token(token: str) -> Optional[str]:
    """
    Verify a JWT token and extract the email

    Args:
        token: JWT token string

    Returns:
        Email from token payload or None if invalid
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        return email
    except JWTError:
        return None
'''


def get_dependencies_py():
    """Generate dependencies.py content"""
    return '''"""
FastAPI Dependencies
Functions for protecting routes and getting current user
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.auth import verify_token

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency to get the current authenticated user

    Args:
        token: JWT token from request
        db: Database session

    Returns:
        Current user object

    Raises:
        HTTPException: If token is invalid or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    email = verify_token(token)
    if email is None:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to get the current active user

    Args:
        current_user: Current user from get_current_user

    Returns:
        Current active user object

    Raises:
        HTTPException: If user is inactive
    """
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")

    return current_user
'''


def get_routes_init_py():
    """Generate routes __init__.py content"""
    return '''"""
Routes package initialization
"""
'''


def get_auth_routes_py():
    """Generate routes/auth.py content"""
    return '''"""
Authentication Routes
Register, login, and token management endpoints
"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas import UserCreate, UserResponse, Token
from app.auth import verify_password, get_password_hash, create_access_token
from app.config import settings

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user

    Args:
        user: User registration data
        db: Database session

    Returns:
        Created user object

    Raises:
        HTTPException: If email already exists
    """
    # Check if user already exists
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create new user
    hashed_password = get_password_hash(user.password)
    db_user = User(email=user.email, hashed_password=hashed_password)

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Login endpoint - returns JWT token

    Args:
        form_data: OAuth2 form with username (email) and password
        db: Database session

    Returns:
        JWT access token

    Raises:
        HTTPException: If credentials are invalid
    """
    # Find user by email (username field in OAuth2)
    user = db.query(User).filter(User.email == form_data.username).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}


# Frontend routes
@router.get("/login-page", response_class=HTMLResponse)
async def login_page(request: Request):
    """Render login page"""
    return templates.TemplateResponse("login.html", {"request": request})


@router.get("/register-page", response_class=HTMLResponse)
async def register_page(request: Request):
    """Render registration page"""
    return templates.TemplateResponse("register.html", {"request": request})
'''


def get_users_routes_py():
    """Generate routes/users.py content"""
    return '''"""
User Routes
Protected routes for user management
"""
from typing import List
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas import UserResponse
from app.dependencies import get_current_active_user

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    """
    Get current user information

    Args:
        current_user: Current authenticated user

    Returns:
        Current user object
    """
    return current_user


@router.get("/", response_model=List[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    List all users (protected route)

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        db: Database session
        current_user: Current authenticated user

    Returns:
        List of users
    """
    users = db.query(User).offset(skip).limit(limit).all()
    return users


# Frontend routes
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Render dashboard page (protected)"""
    return templates.TemplateResponse("dashboard.html", {"request": request})
'''


def get_requirements_txt(db_type):
    """Generate requirements.txt content"""
    db_driver = "psycopg2-binary" if db_type == "postgresql" else ""

    requirements = f'''fastapi==0.109.0
uvicorn[standard]==0.27.0
sqlalchemy==2.0.25
pydantic==2.5.3
pydantic-settings==2.1.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
jinja2==3.1.3
email-validator==2.1.0.post1
'''

    if db_driver:
        requirements += f'{db_driver}==2.9.9\n'

    return requirements


def get_env_example(db_type):
    """Generate .env.example content"""
    if db_type == "postgresql":
        db_url = "postgresql://user:password@localhost/dbname"
    else:
        db_url = "sqlite:///./app.db"

    return f'''# Application Settings
APP_NAME=FastAPI Auth App
DEBUG=False

# Security - CHANGE THIS IN PRODUCTION!
SECRET_KEY=your-secret-key-here-change-in-production-use-openssl-rand-hex-32

# Database
DATABASE_URL={db_url}

# Token Settings
ACCESS_TOKEN_EXPIRE_MINUTES=30
'''


def get_gitignore():
    """Generate .gitignore content"""
    return '''# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Environment
.env
.env.local

# Database
*.db
*.sqlite
*.sqlite3

# OS
.DS_Store
Thumbs.db
'''


def get_run_py():
    """Generate run.py content"""
    return '''#!/usr/bin/env python3
"""
Application Runner
Simple script to start the FastAPI application
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
'''


def get_style_css():
    """Generate modern Apple-inspired CSS"""
    return '''/* Modern Apple-inspired Stylesheet */

:root {
    --primary-color: #007AFF;
    --primary-hover: #0051D5;
    --background: #FFFFFF;
    --surface: #F5F5F7;
    --text-primary: #1D1D1F;
    --text-secondary: #86868B;
    --border: #D2D2D7;
    --error: #FF3B30;
    --success: #34C759;
    --shadow: rgba(0, 0, 0, 0.1);
    --radius: 12px;
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
    background: var(--background);
    color: var(--text-primary);
    line-height: 1.6;
    min-height: 100vh;
}

/* Typography */
h1 {
    font-size: 2.5rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    margin-bottom: 0.5rem;
}

h2 {
    font-size: 2rem;
    font-weight: 600;
    letter-spacing: -0.02em;
    margin-bottom: 1rem;
}

p {
    color: var(--text-secondary);
    font-size: 1rem;
    margin-bottom: 1rem;
}

/* Container */
.container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 2rem;
}

/* Navigation */
nav {
    background: rgba(255, 255, 255, 0.8);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border);
    position: sticky;
    top: 0;
    z-index: 100;
}

nav .container {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1rem 2rem;
}

nav .logo {
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--text-primary);
    text-decoration: none;
}

nav ul {
    list-style: none;
    display: flex;
    gap: 2rem;
}

nav a {
    color: var(--text-primary);
    text-decoration: none;
    font-weight: 500;
    transition: color 0.2s;
}

nav a:hover {
    color: var(--primary-color);
}

/* Cards */
.card {
    background: var(--background);
    border-radius: var(--radius);
    padding: 2rem;
    box-shadow: 0 4px 6px var(--shadow), 0 1px 3px var(--shadow);
    margin-bottom: 1.5rem;
}

/* Forms */
.form-container {
    max-width: 440px;
    margin: 4rem auto;
}

.form-group {
    margin-bottom: 1.5rem;
}

label {
    display: block;
    font-weight: 500;
    margin-bottom: 0.5rem;
    color: var(--text-primary);
}

input[type="text"],
input[type="email"],
input[type="password"] {
    width: 100%;
    padding: 0.875rem 1rem;
    font-size: 1rem;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--background);
    transition: all 0.2s;
    font-family: inherit;
}

input:focus {
    outline: none;
    border-color: var(--primary-color);
    box-shadow: 0 0 0 4px rgba(0, 122, 255, 0.1);
}

/* Buttons */
.btn {
    display: inline-block;
    padding: 0.875rem 1.5rem;
    font-size: 1rem;
    font-weight: 600;
    text-align: center;
    text-decoration: none;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.2s;
    font-family: inherit;
}

.btn-primary {
    background: var(--primary-color);
    color: white;
}

.btn-primary:hover {
    background: var(--primary-hover);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(0, 122, 255, 0.3);
}

.btn-secondary {
    background: var(--surface);
    color: var(--text-primary);
}

.btn-secondary:hover {
    background: #E8E8ED;
}

.btn-block {
    width: 100%;
}

/* Hero Section */
.hero {
    text-align: center;
    padding: 6rem 2rem;
    background: linear-gradient(135deg, var(--surface) 0%, var(--background) 100%);
}

.hero h1 {
    margin-bottom: 1rem;
}

.hero p {
    font-size: 1.25rem;
    margin-bottom: 2rem;
    max-width: 600px;
    margin-left: auto;
    margin-right: auto;
}

/* Dashboard */
.dashboard-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 1.5rem;
    margin-top: 2rem;
}

.stat-card {
    background: var(--surface);
    border-radius: var(--radius);
    padding: 1.5rem;
    text-align: center;
}

.stat-value {
    font-size: 2.5rem;
    font-weight: 700;
    color: var(--primary-color);
    display: block;
    margin-bottom: 0.5rem;
}

.stat-label {
    color: var(--text-secondary);
    font-size: 0.875rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* Alerts */
.alert {
    padding: 1rem 1.25rem;
    border-radius: 8px;
    margin-bottom: 1.5rem;
}

.alert-error {
    background: #FFE5E5;
    color: var(--error);
    border: 1px solid var(--error);
}

.alert-success {
    background: #E5F8ED;
    color: var(--success);
    border: 1px solid var(--success);
}

/* Links */
.link {
    color: var(--primary-color);
    text-decoration: none;
    font-weight: 500;
}

.link:hover {
    text-decoration: underline;
}

/* Utilities */
.text-center {
    text-align: center;
}

.mt-1 { margin-top: 0.5rem; }
.mt-2 { margin-top: 1rem; }
.mt-3 { margin-top: 1.5rem; }
.mt-4 { margin-top: 2rem; }

.mb-1 { margin-bottom: 0.5rem; }
.mb-2 { margin-bottom: 1rem; }
.mb-3 { margin-bottom: 1.5rem; }
.mb-4 { margin-bottom: 2rem; }

/* Responsive */
@media (max-width: 768px) {
    h1 {
        font-size: 2rem;
    }

    h2 {
        font-size: 1.5rem;
    }

    .hero {
        padding: 3rem 1rem;
    }

    nav ul {
        gap: 1rem;
    }

    .dashboard-grid {
        grid-template-columns: 1fr;
    }
}
'''


def get_base_html():
    """Generate base.html template"""
    return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}FastAPI Auth App{% endblock %}</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <nav>
        <div class="container">
            <a href="/" class="logo">FastAPI Auth</a>
            <ul>
                {% block nav %}
                <li><a href="/">Home</a></li>
                <li><a href="/api/auth/login-page">Login</a></li>
                <li><a href="/api/auth/register-page">Register</a></li>
                {% endblock %}
            </ul>
        </div>
    </nav>

    <main>
        {% block content %}{% endblock %}
    </main>

    {% block scripts %}{% endblock %}
</body>
</html>
'''


def get_index_html():
    """Generate index.html template"""
    return '''{% extends "base.html" %}

{% block title %}Home - FastAPI Auth App{% endblock %}

{% block content %}
<div class="hero">
    <div class="container">
        <h1>Welcome to FastAPI Auth</h1>
        <p>A modern, production-ready authentication system built with FastAPI</p>
        <div class="mt-4">
            <a href="/api/auth/login-page" class="btn btn-primary">Get Started</a>
            <a href="/docs" class="btn btn-secondary" style="margin-left: 1rem;">API Docs</a>
        </div>
    </div>
</div>

<div class="container">
    <div class="dashboard-grid">
        <div class="stat-card">
            <span class="stat-value">🔐</span>
            <span class="stat-label">Secure Authentication</span>
            <p class="mt-2">JWT-based authentication with bcrypt password hashing</p>
        </div>

        <div class="stat-card">
            <span class="stat-value">⚡</span>
            <span class="stat-label">Fast & Modern</span>
            <p class="mt-2">Built with FastAPI for high performance</p>
        </div>

        <div class="stat-card">
            <span class="stat-value">🎨</span>
            <span class="stat-label">Beautiful UI</span>
            <p class="mt-2">Clean, minimalist design inspired by Apple</p>
        </div>
    </div>
</div>
{% endblock %}
'''


def get_login_html():
    """Generate login.html template"""
    return '''{% extends "base.html" %}

{% block title %}Login - FastAPI Auth App{% endblock %}

{% block content %}
<div class="form-container">
    <div class="card">
        <h2 class="text-center">Sign In</h2>
        <p class="text-center mb-4">Enter your credentials to access your account</p>

        <div id="error-message" class="alert alert-error" style="display: none;"></div>

        <form id="login-form">
            <div class="form-group">
                <label for="email">Email</label>
                <input type="email" id="email" name="email" required>
            </div>

            <div class="form-group">
                <label for="password">Password</label>
                <input type="password" id="password" name="password" required>
            </div>

            <button type="submit" class="btn btn-primary btn-block">Sign In</button>
        </form>

        <p class="text-center mt-3">
            Don't have an account?
            <a href="/api/auth/register-page" class="link">Sign up</a>
        </p>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    const errorDiv = document.getElementById('error-message');

    try {
        const formData = new URLSearchParams();
        formData.append('username', email);
        formData.append('password', password);

        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: formData
        });

        if (response.ok) {
            const data = await response.json();
            localStorage.setItem('access_token', data.access_token);
            window.location.href = '/api/users/dashboard';
        } else {
            const error = await response.json();
            errorDiv.textContent = error.detail || 'Login failed';
            errorDiv.style.display = 'block';
        }
    } catch (error) {
        errorDiv.textContent = 'An error occurred. Please try again.';
        errorDiv.style.display = 'block';
    }
});
</script>
{% endblock %}
'''


def get_register_html():
    """Generate register.html template"""
    return '''{% extends "base.html" %}

{% block title %}Register - FastAPI Auth App{% endblock %}

{% block content %}
<div class="form-container">
    <div class="card">
        <h2 class="text-center">Create Account</h2>
        <p class="text-center mb-4">Sign up to get started</p>

        <div id="error-message" class="alert alert-error" style="display: none;"></div>
        <div id="success-message" class="alert alert-success" style="display: none;"></div>

        <form id="register-form">
            <div class="form-group">
                <label for="email">Email</label>
                <input type="email" id="email" name="email" required>
            </div>

            <div class="form-group">
                <label for="password">Password</label>
                <input type="password" id="password" name="password" required minlength="6">
                <small style="color: var(--text-secondary);">Must be at least 6 characters</small>
            </div>

            <button type="submit" class="btn btn-primary btn-block">Create Account</button>
        </form>

        <p class="text-center mt-3">
            Already have an account?
            <a href="/api/auth/login-page" class="link">Sign in</a>
        </p>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    const errorDiv = document.getElementById('error-message');
    const successDiv = document.getElementById('success-message');

    errorDiv.style.display = 'none';
    successDiv.style.display = 'none';

    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, password })
        });

        if (response.ok) {
            successDiv.textContent = 'Account created successfully! Redirecting to login...';
            successDiv.style.display = 'block';
            setTimeout(() => {
                window.location.href = '/api/auth/login-page';
            }, 2000);
        } else {
            const error = await response.json();
            errorDiv.textContent = error.detail || 'Registration failed';
            errorDiv.style.display = 'block';
        }
    } catch (error) {
        errorDiv.textContent = 'An error occurred. Please try again.';
        errorDiv.style.display = 'block';
    }
});
</script>
{% endblock %}
'''


def get_dashboard_html():
    """Generate dashboard.html template"""
    return '''{% extends "base.html" %}

{% block title %}Dashboard - FastAPI Auth App{% endblock %}

{% block nav %}
<li><a href="/">Home</a></li>
<li><a href="/api/users/dashboard">Dashboard</a></li>
<li><a href="#" id="logout-link">Logout</a></li>
{% endblock %}

{% block content %}
<div class="container" style="margin-top: 3rem;">
    <h1>Dashboard</h1>
    <p>Welcome to your protected dashboard!</p>

    <div class="dashboard-grid">
        <div class="card">
            <h3>Your Profile</h3>
            <div id="user-info">
                <p><strong>Email:</strong> <span id="user-email">Loading...</span></p>
                <p><strong>Status:</strong> <span id="user-status">Loading...</span></p>
                <p><strong>Member Since:</strong> <span id="user-created">Loading...</span></p>
            </div>
        </div>

        <div class="card">
            <h3>Quick Actions</h3>
            <p>This is a protected route. Only authenticated users can see this page.</p>
            <a href="/docs" class="btn btn-primary mt-2">View API Docs</a>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
// Load user info on page load
async function loadUserInfo() {
    const token = localStorage.getItem('access_token');

    if (!token) {
        window.location.href = '/api/auth/login-page';
        return;
    }

    try {
        const response = await fetch('/api/users/me', {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (response.ok) {
            const user = await response.json();
            document.getElementById('user-email').textContent = user.email;
            document.getElementById('user-status').textContent = user.is_active ? 'Active' : 'Inactive';
            document.getElementById('user-created').textContent = new Date(user.created_at).toLocaleDateString();
        } else {
            localStorage.removeItem('access_token');
            window.location.href = '/api/auth/login-page';
        }
    } catch (error) {
        console.error('Error loading user info:', error);
        window.location.href = '/api/auth/login-page';
    }
}

// Logout functionality
document.getElementById('logout-link').addEventListener('click', (e) => {
    e.preventDefault();
    localStorage.removeItem('access_token');
    window.location.href = '/';
});

loadUserInfo();
</script>
{% endblock %}
'''


def get_app_init_py():
    """Generate app/__init__.py content"""
    return '''"""
FastAPI Authentication Application
"""
__version__ = "1.0.0"
'''


def get_readme(project_name, db_type):
    """Generate README.md content"""
    db_setup = ""
    if db_type == "postgresql":
        db_setup = '''
3. Set up PostgreSQL database:
   - Create a database: `createdb your_database_name`
   - Update the DATABASE_URL in .env with your credentials
'''
    else:
        db_setup = '''
3. The SQLite database will be created automatically on first run
'''

    return f'''# {project_name.replace("_", " ").title()}

A modern FastAPI application with authentication and beautiful UI.

## Features

- 🔐 JWT-based authentication
- 🔒 Bcrypt password hashing
- 💾 SQLAlchemy ORM ({db_type.upper()})
- 🎨 Modern Apple-inspired UI
- 📱 Responsive design
- ✅ Request/response validation with Pydantic
- 📚 Auto-generated API documentation

## Quick Start

1. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
{db_setup}

4. Copy .env.example to .env and update the SECRET_KEY:
   ```bash
   cp .env.example .env
   ```

   Generate a secure secret key:
   ```bash
   openssl rand -hex 32
   ```

5. Run the application:
   ```bash
   python run.py
   ```

6. Visit http://localhost:8000

## API Endpoints

- `GET /` - API root
- `GET /health` - Health check
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login (get JWT token)
- `GET /api/users/me` - Get current user (protected)
- `GET /api/users/` - List all users (protected)

## Web Pages

- `/` - Home page
- `/api/auth/login-page` - Login page
- `/api/auth/register-page` - Registration page
- `/api/users/dashboard` - Dashboard (protected)

## Documentation

Interactive API documentation is available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
{project_name}/
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI app initialization
│   ├── config.py         # Configuration
│   ├── database.py       # Database setup
│   ├── models.py         # SQLAlchemy models
│   ├── schemas.py        # Pydantic schemas
│   ├── auth.py           # Authentication utilities
│   ├── dependencies.py   # FastAPI dependencies
│   └── routes/
│       ├── auth.py       # Auth endpoints
│       └── users.py      # User endpoints
├── static/
│   └── css/
│       └── style.css     # Modern styling
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   └── dashboard.html
├── requirements.txt
├── .env.example
├── .gitignore
└── run.py
```

## Security

- Passwords are hashed using bcrypt
- JWT tokens for stateless authentication
- Protected routes require valid JWT token
- SECRET_KEY should be changed in production

## Development

The application runs in development mode with auto-reload enabled.

To run in production, use:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## License

MIT
'''


def write_file(path, content):
    """Write content to file"""
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"  ✓ {path}")


def create_project(project_name, db_type, output_dir):
    """Create the complete FastAPI project"""
    print(f"\n🏗️  Creating project '{project_name}'...\n")

    # Create base directory
    base_path = Path(output_dir) / project_name
    if base_path.exists():
        print(f"❌ Directory '{base_path}' already exists!")
        sys.exit(1)

    base_path.mkdir(parents=True)

    # Create directory structure
    print("📁 Creating directory structure...")
    create_directory_structure(base_path)

    # Create app files
    print("\n📝 Creating application files...")
    write_file(base_path / "app" / "__init__.py", get_app_init_py())
    write_file(base_path / "app" / "main.py", get_main_py())
    write_file(base_path / "app" / "config.py", get_config_py(db_type))
    write_file(base_path / "app" / "database.py", get_database_py())
    write_file(base_path / "app" / "models.py", get_models_py())
    write_file(base_path / "app" / "schemas.py", get_schemas_py())
    write_file(base_path / "app" / "auth.py", get_auth_py())
    write_file(base_path / "app" / "dependencies.py", get_dependencies_py())

    # Create routes
    print("\n🛣️  Creating routes...")
    write_file(base_path / "app" / "routes" / "__init__.py", get_routes_init_py())
    write_file(base_path / "app" / "routes" / "auth.py", get_auth_routes_py())
    write_file(base_path / "app" / "routes" / "users.py", get_users_routes_py())

    # Create static files
    print("\n🎨 Creating static files...")
    write_file(base_path / "static" / "css" / "style.css", get_style_css())

    # Create templates
    print("\n📄 Creating templates...")
    write_file(base_path / "templates" / "base.html", get_base_html())
    write_file(base_path / "templates" / "index.html", get_index_html())
    write_file(base_path / "templates" / "login.html", get_login_html())
    write_file(base_path / "templates" / "register.html", get_register_html())
    write_file(base_path / "templates" / "dashboard.html", get_dashboard_html())

    # Create config files
    print("\n⚙️  Creating configuration files...")
    write_file(base_path / "requirements.txt", get_requirements_txt(db_type))
    write_file(base_path / ".env.example", get_env_example(db_type))
    write_file(base_path / ".gitignore", get_gitignore())
    write_file(base_path / "run.py", get_run_py())
    write_file(base_path / "README.md", get_readme(project_name, db_type))

    # Make run.py executable
    os.chmod(base_path / "run.py", 0o755)

    print("\n" + "=" * 60)
    print("✅ Project created successfully!")
    print("=" * 60)
    print(f"\n📦 Project location: {base_path}")
    print("\n🚀 Next steps:")
    print(f"   cd {project_name}")
    print("   python -m venv venv")
    print("   source venv/bin/activate  # On Windows: venv\\Scripts\\activate")
    print("   pip install -r requirements.txt")
    print("   cp .env.example .env")
    print("   # Edit .env and set a secure SECRET_KEY")
    print("   python run.py")
    print("\n🌐 Then visit: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    print("\n")


def main():
    """Main function"""
    try:
        project_name, db_type, output_dir = get_user_input()
        create_project(project_name, db_type, output_dir)
    except KeyboardInterrupt:
        print("\n\n❌ Cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
