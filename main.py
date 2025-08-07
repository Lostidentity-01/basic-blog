import os
import time

from random import random, randint
from time import strftime

import bleach
from flask_login import current_user, login_required, login_user, logout_user,LoginManager, UserMixin
from flask import render_template, session, redirect, url_for, request, flash,Flask
from flask_sqlalchemy import SQLAlchemy
from flask_ckeditor import CKEditor,CKEditorField
from flask_ckeditor.utils import cleanify
from flask_wtf import FlaskForm
from wtforms.fields.simple import StringField, SubmitField
from wtforms.validators import InputRequired
from sqlalchemy.orm import mapped_column, DeclarativeBase, Session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from sendemail import send_email


from dotenv import load_dotenv
load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
app.config['SQLALCHEMY_ECHO'] = True
db = SQLAlchemy(app)
ckeditor = CKEditor(app)
login_manager = LoginManager(app)
TAGS = ["Other","Lifestyle","Tech","AI"] #hardcoded tags for current idea of blog


class Base(DeclarativeBase):
    pass

def list_tag(tag):
    """turns csv tags into a list as SQL database doesn't hold lists"""
    tag_list = tag.tags.split(",")
    return tag_list

def check_commit():
    try:
        db.session.commit()
        return True
    except Exception as err:
        db.session.rollback()
        print(err)
        return False

class User(db.Model, UserMixin):
    """Class for users: id, name, mail, password(hashed), role, verified and methods{generate_hash/verify_password/verify}"""
    __tablename__ = "users"
    id = mapped_column(db.Integer, primary_key=True)
    name = mapped_column(db.String)
    email = mapped_column(db.String, unique=True)
    password = mapped_column(db.String)
    role = mapped_column(db.String, default="user")
    verified = mapped_column(db.Boolean, default=False)
    def generate_hash(self):
        """Generate a hashed password for the given password"""
        self.password = generate_password_hash(self.password, salt_length=4, method='pbkdf2:sha256')
    def verify_password(self, password):
        """checks the password against the stored hashed password"""
        return check_password_hash(self.password, password)
    def verify(self):
        """Verifies the user to be able to log in"""
        self.verified = True

class Post(db.Model):
    """Table that stores post details with the user_id, name and has relationship with 'users' table"""
    __tablename__ = "posts"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String)
    body = db.Column(db.String)
    name = mapped_column(db.String)
    tags = db.Column(db.String, nullable=True)
    likes = db.Column(db.Integer, default=0)
    liked_by = db.Column(db.String,default="")
    created_at = mapped_column(db.DateTime, default=datetime.now())
    time_elapsed = mapped_column(db.String, default="Just now")
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    user = db.relationship("User", backref="posts", lazy="select")
    approved = db.Column(db.Boolean, default=False)
    def since(self):
        """To give the post attribute 'since_created' value for when it was created: in hours or days ago"""
        self.time_elapsed = datetime.now().replace(second=0, microsecond=0) - self.created_at.replace(second=0, microsecond=0)
        self.time_elapsed = f"{self.time_elapsed.days} days " + f"{self.time_elapsed.seconds // 3600} hours " + "ago"
        return

class Comment(db.Model):
    """Table that stores comments about the post"""
    __tablename__ = "comments"
    id = mapped_column(db.Integer, primary_key=True)
    post_id = mapped_column(db.Integer, db.ForeignKey('posts.id'))
    content = mapped_column(db.String, nullable=False)
    by = mapped_column(db.String)
    user_id = mapped_column(db.Integer, db.ForeignKey('users.id'))
    timestamp = mapped_column(db.DateTime)
    user = db.relationship("User", backref="comments", lazy="select")
    post = db.relationship("Post", backref="comments", lazy="select")

class PostForm(FlaskForm):
    title = StringField('Title', validators=[InputRequired()])
    body = CKEditorField('Body', validators=[InputRequired()])
    submit = SubmitField('Submit')

class LoginForm(FlaskForm):
    name = StringField('Username: ', validators=[InputRequired()], render_kw={"placeholder": "Username"})
    email = StringField('Email: ', validators=[InputRequired()], render_kw={"placeholder": "Email"})
    password = StringField('Password: ', validators=[InputRequired()], render_kw={"placeholder": "Password"})
    submit = SubmitField('Submit')

class Otp(db.Model):
    """table that stores OTP and their email"""
    __tablename__ = 'otp'
    id = db.Column(db.Integer, primary_key=True)
    otp = db.Column(db.String(255))
    email = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    user = db.relationship("User", backref="otp", lazy="select")
    verified = db.Column(db.Boolean, default=False)
    def generate_otp(self):
        """Generates an OTP"""
        self.otp = ""
        for _ in range(6):
            self.otp += str(randint(0,9))
    def not_expired(self):
        """Checks if the OTP is expired"""
        time_ = datetime.now() - self.timestamp
        if time_ < timedelta(minutes=5):
            return True
        else:
            return False

###Hardcoded user and admin###
# user = User(name="User1", email="user1", password="password", role="user", verified=True)
# admin = User(name="admin", email="admin@email.com", password="password", role="admin", verified=True)
# admin.generate_hash()
# with app.app_context():
#     db.session.add(admin)
#     db.session.commit()

# with app.app_context():
    # db.drop_all()
    # db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)

@app.route('/', methods=['GET', 'POST'])
def home():
    """Route for home page. Renders all post on the home page"""
    tags = []
    print(f"request.args = {request.args.to_dict()}")
    posts = Post.query.filter_by(approved=True).all()
    for post in posts:
        post.since()
    if request.args :
        args = request.args.to_dict()
        for key, value in args.items():
            if value not in tags:
                tags.append(value)
            else:
                tags.remove(value)
        return render_template("index.html", posts=posts, TAGS=TAGS, tags=tags)

    return render_template("index.html", posts=posts, TAGS=TAGS, tags=tags)

@app.route('/blogs', methods=['GET', 'POST'])
@login_required
def blogs():
    """Route for blog page. Renders all user posts on the blog page for user and approve posts option for admin"""
    if current_user.role == "admin":
        posts = db.session.query(Post).all()
        for post in posts:
            post.since()
    else:
        posts = Post.query.filter_by(user_id=current_user.id).all()
        for post in posts:
            post.since()
    return render_template("blogs.html", posts=posts)

@app.route('/edit/<id>', methods=['GET', 'POST'])
@login_required
def edit_post(id):
    """Route for edit post page. Renders edit post page where you can change the post title and post body not tags yet"""
    form = PostForm()
    post_to_edit = Post.query.get(id)
    if request.method == 'GET':
        form.title.data = post_to_edit.title
        form.body.data = post_to_edit.body
    if request.method == 'POST' and current_user.role == "admin":
        post_to_edit = Post.query.get(id)
        post_to_edit.approved = True
        db.session.add(post_to_edit)
        # db.session.commit()
        check_commit()
        return redirect(url_for('home'))
    elif request.method == "POST":
        post_to_edit.title = cleanify(form.title.data)
        clean_text = bleach.clean(form.body.data, tags=[], strip=True)
        clean_text = clean_text.replace("&nbsp;","")
        post_to_edit.body = clean_text
        post_to_edit.approved = False
        db.session.add(post_to_edit)
        check_commit()
        return redirect(url_for('blogs'))
    return render_template("edit.html", post=post_to_edit, form=form)

@app.route('/approve/<id>', methods=['GET', 'POST'])
@login_required
def approve(id):
    """For admin to approve posts"""
    if current_user.role == "admin":
        post_to_edit = Post.query.get(id)
        post_to_edit.approved = True
        db.session.add(post_to_edit)
        check_commit()
        return redirect(url_for('home'))
    return redirect(url_for('blogs'))

@app.route('/delete/<id>', methods=['GET', 'POST'])
@login_required
def delete(id):
    """For user and admin to delete posts"""
    form = PostForm()
    post = Post.query.get(id)
    if request.method == "POST":
        db.session.delete(post)
        check_commit()
        flash("Post Deleted", "success")
        return redirect(url_for('blogs'))
    return render_template("confirm_delete.html", id=id, post=post, form=form)

@app.route('/delete_com/<id>', methods=['GET', 'POST'])
@login_required
def delcom(id):
    """For user and admin to delete posts"""
    print(id)
    comment = Comment.query.get(id)
    db.session.delete(comment)
    check_commit()
    flash("Comment Deleted", "success")
    return redirect(url_for('home'))

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """For admin and users to add/create posts"""
    form = PostForm()
    if form.validate_on_submit():
        if current_user.role == 'admin':
            tags = []
            clean_text = bleach.clean(form.body.data, tags=[], strip=True)
            clean_text = clean_text.replace("&nbsp;", "")
            for n in range(1,5):
                if request.form.get(str(n)) != None:
                    tags.append(request.form.get(str(n)))
            tag = ','.join(tags)
            post = Post(title=form.title.data, body=clean_text, user_id=current_user.id, tags=tag, name=current_user.name,created_at=datetime.now() ,approved=True)
            db.session.add(post)
            check_commit()
            flash("Post Created", "success")
        else:
            tags=[]
            clean_text = bleach.clean(form.body.data, tags=[], strip=True)
            clean_text = clean_text.replace("&nbsp;", "")
            for n in range(1,5):
                if request.form.get(str(n)) != None:
                    tags.append(request.form.get(str(n)))
            tag = ','.join(tags)
            post = Post(title=form.title.data, body=clean_text, user_id=current_user.id, tags=tag, name=current_user.name)
            db.session.add(post)
            check_commit()
            flash("Requested to create post", "success")
        return redirect(url_for('home'))
    return render_template("make_post.html", form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    """For admin and users to login"""
    form = LoginForm()
    if request.method == "POST" and current_user.is_anonymous:
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.verify_password(form.password.data):
            login_user(user)
            return redirect(url_for('home'))
        else:
            flash("Login Unsuccessful", "danger")
    elif not current_user.is_anonymous:
        flash(f"{current_user.name} is already logged in", "info")
        return redirect(url_for('home'))
    return render_template("login.html", form=form)

@app.route('/logout')
@login_required
def logout():
    """For admin and users to logout"""
    logout_user()
    return redirect(url_for('home'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Sign up page"""
    form = LoginForm()
    if form.validate_on_submit() and not current_user.is_authenticated:
        password = form.password.data
        user = User(name=request.form.get('name'),email=request.form.get('email'), password=password)
        user.generate_hash()
        db.session.add(user)
        check_commit()
        if user and user.verified == False:
            return redirect(url_for('otp', id=user.id))
    elif not current_user.is_anonymous:
        flash(f"{current_user.name} is already logged in", "info")
        return redirect(url_for('home'))
    return render_template('sign_up.html', form=form)

@app.route('/otp/<id>', methods=['GET', 'POST'])
def otp(id):
    """For users to get otp on their given email address when signing up"""
    print(id)
    if request.method != "POST":
        user = db.session.get(User, id)
        otp_verify = Otp(email=user.email, timestamp=datetime.now(), user_id=id)
        otp_verify.generate_otp()
        db.session.add(otp_verify)
        check_commit()
        send_email(otp_verify)
    if request.method == "POST":
        user = db.session.get(User, id)
        otp_verify = Otp.query.filter_by(user_id=id).order_by(Otp.id.desc()).first()
        if otp_verify and otp_verify.otp == request.form.get("otp"):
            a = otp_verify.not_expired()
            if a: #otp_verify.not_expired():
                flash(f"{user.name}'s OTP is valid", "success")
                db.session.add(user)
                db.session.commit()
                time.sleep(1)
                db.session.delete(otp_verify)
                check_commit()
                return redirect(url_for('login'))
        elif not otp_verify.not_expired(): #otp_verify.not_expired():
            flash("OTP Expired", "danger")
            db.session.delete(otp_verify)
            db.session.commit()
            db.session.delete(user)
            check_commit()
            return redirect(url_for('signup'))
        else:
            flash("Wrong OTP", "danger")
    return render_template("otp_verification.html", user=otp_verify)

@app.route('/liked/<id>', methods=['GET', 'POST'])
@login_required
def liked(id):
    """Liking a post"""
    post = db.session.get(Post, id)
    if post.likes == 0:
        post.liked_by += f"{current_user.id},"
        post.likes += 1
    else:
        users = post.liked_by.split(",")
        print(users)
        if str(current_user.id) not in users:
            post.liked_by += f"{current_user.id},"
            post.likes += 1
        else:
            users.remove(str(current_user.id))
            post.liked_by = ','.join(users)
            post.likes -= 1
    db.session.add(post)
    check_commit()
    return redirect(url_for('home'))

@app.route('/comment/<id>', methods=['GET', 'POST'])
@login_required
def comment(id):
    """Commenting on a post"""
    if request.method == "POST":
        post = db.session.get(Post, id)
        comment_passed = request.form.get("comments")
        comment = Comment(post_id=post.id, content=comment_passed, by=current_user.name, user_id=current_user.id, timestamp=datetime.now())
        db.session.add(comment)
        check_commit()
        return redirect(url_for('post',id=id))
    return redirect(url_for('post', id=id))

@app.route('/<id>', methods=['GET', 'POST'])
@login_required
def post(id):
    """Showing a post"""
    post = db.session.get(Post, id)
    return render_template("post.html", post=post)

if __name__ == "__main__":
    app.run(debug=True)