from flask import Flask, request, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# Database configuration
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    'DATABASE_URL', 
    'sqlite:///' + os.path.join(basedir, 'students.db')
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ─── MODELS ───────────────────────────────────────────────────────────────────

class Student(db.Model):
    __tablename__ = 'students'
    
    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(100), nullable=False)
    roll_no     = db.Column(db.String(20), unique=True, nullable=False)
    email       = db.Column(db.String(120), unique=True, nullable=False)
    phone       = db.Column(db.String(15))
    course      = db.Column(db.String(100), nullable=False)
    semester    = db.Column(db.Integer, nullable=False)
    cgpa        = db.Column(db.Float, default=0.0)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id':         self.id,
            'name':       self.name,
            'roll_no':    self.roll_no,
            'email':      self.email,
            'phone':      self.phone or '',
            'course':     self.course,
            'semester':   self.semester,
            'cgpa':       self.cgpa,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }

# ─── ROUTES ───────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

# GET all students + search
@app.route('/api/students', methods=['GET'])
def get_students():
    search = request.args.get('search', '').strip()
    query  = Student.query
    if search:
        like = f'%{search}%'
        query = query.filter(
            db.or_(
                Student.name.ilike(like),
                Student.roll_no.ilike(like),
                Student.course.ilike(like),
            )
        )
    students = query.order_by(Student.created_at.desc()).all()
    return jsonify({'success': True, 'students': [s.to_dict() for s in students], 'total': len(students)})

# GET single student
@app.route('/api/students/<int:student_id>', methods=['GET'])
def get_student(student_id):
    student = Student.query.get_or_404(student_id)
    return jsonify({'success': True, 'student': student.to_dict()})

# CREATE student
@app.route('/api/students', methods=['POST'])
def create_student():
    data = request.get_json()
    required = ['name', 'roll_no', 'email', 'course', 'semester']
    for field in required:
        if not data.get(field):
            return jsonify({'success': False, 'error': f'{field} is required'}), 400

    if Student.query.filter_by(roll_no=data['roll_no']).first():
        return jsonify({'success': False, 'error': 'Roll number already exists'}), 409
    if Student.query.filter_by(email=data['email']).first():
        return jsonify({'success': False, 'error': 'Email already exists'}), 409

    student = Student(
        name     = data['name'].strip(),
        roll_no  = data['roll_no'].strip().upper(),
        email    = data['email'].strip().lower(),
        phone    = data.get('phone', '').strip(),
        course   = data['course'].strip(),
        semester = int(data['semester']),
        cgpa     = float(data.get('cgpa', 0.0)),
    )
    db.session.add(student)
    db.session.commit()
    return jsonify({'success': True, 'student': student.to_dict(), 'message': 'Student added successfully'}), 201

# UPDATE student
@app.route('/api/students/<int:student_id>', methods=['PUT'])
def update_student(student_id):
    student = Student.query.get_or_404(student_id)
    data    = request.get_json()

    if 'roll_no' in data:
        existing = Student.query.filter_by(roll_no=data['roll_no']).first()
        if existing and existing.id != student_id:
            return jsonify({'success': False, 'error': 'Roll number already exists'}), 409
    if 'email' in data:
        existing = Student.query.filter_by(email=data['email']).first()
        if existing and existing.id != student_id:
            return jsonify({'success': False, 'error': 'Email already exists'}), 409

    for field in ['name', 'roll_no', 'email', 'phone', 'course', 'semester', 'cgpa']:
        if field in data:
            setattr(student, field, data[field])

    student.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'success': True, 'student': student.to_dict(), 'message': 'Student updated successfully'})

# DELETE student
@app.route('/api/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    db.session.delete(student)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Student deleted successfully'})

# Stats endpoint
@app.route('/api/stats', methods=['GET'])
def get_stats():
    total    = Student.query.count()
    courses  = db.session.query(Student.course, db.func.count(Student.id)).group_by(Student.course).all()
    avg_cgpa = db.session.query(db.func.avg(Student.cgpa)).scalar() or 0
    return jsonify({
        'success':      True,
        'total':        total,
        'avg_cgpa':     round(float(avg_cgpa), 2),
        'courses':      [{'name': c[0], 'count': c[1]} for c in courses],
    })

# ─── INIT ─────────────────────────────────────────────────────────────────────

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=os.environ.get('DEBUG', 'False') == 'True')
