import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory, abort, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "real_university_system_secure_key"
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

DB_NAME = "university.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        university_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL,
        department_code TEXT
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        credit_hours INTEGER,
        department_code TEXT,
        instructor_id INTEGER,
        FOREIGN KEY(instructor_id) REFERENCES users(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        course_id INTEGER,
        UNIQUE(student_id, course_id),
        FOREIGN KEY(student_id) REFERENCES users(id),
        FOREIGN KEY(course_id) REFERENCES courses(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        filename TEXT NOT NULL,
        upload_date TEXT,
        course_id INTEGER,
        FOREIGN KEY(course_id) REFERENCES courses(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        instructions TEXT,
        filename TEXT,
        deadline TEXT,
        course_id INTEGER,
        FOREIGN KEY(course_id) REFERENCES courses(id)
    )''')

    cols = [row[1] for row in c.execute("PRAGMA table_info(assignments)").fetchall()]
    if "filename" not in cols:
        c.execute("ALTER TABLE assignments ADD COLUMN filename TEXT")
    
    c.execute('''CREATE TABLE IF NOT EXISTS submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        assignment_id INTEGER,
        student_id INTEGER,
        filename TEXT NOT NULL,
        submitted_at TEXT,
        score INTEGER,
        feedback TEXT,
        FOREIGN KEY(assignment_id) REFERENCES assignments(id),
        FOREIGN KEY(student_id) REFERENCES users(id)
    )''')

    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        # 1. حساب الأدمن الرئيسي
        c.execute("INSERT INTO users (university_id, name, email, password, role, department_code) VALUES ('1111', 'System Administrator', '1111@uni.edu', '1111', 'Admin', '00')")
        
        # 2. قوائم أسماء الدكاترة المصريين (10 دكاترة لكل قسم)
        prof_names = {
            '01': [
                'Prof. Dr. Mahmoud El-Sayed', 'Prof. Dr. Hisham Abdelrahman', 'Prof. Dr. Nadia Mansour',
                'Dr. Tامر Soliman', 'Dr. Sherif El-Kady', 'Dr. Mona Zaki', 'Dr. Khaled El-Gendy',
                'Dr. Nevine Lotfy', 'Dr. Ashraf Hamdy', 'Dr. Osama El-Shazly'
            ],
            '02': [
                'Prof. Dr. Wael Radwan', 'Prof. Dr. Magdy Roshdy', 'Prof. Dr. Hاتم El-Nahhas',
                'Dr. Medhat Saleh', 'Dr. Samer El-Halawany', 'Dr. Heba Mostafa', 'Dr. Ayman Kandil',
                'Dr. Essam El-Haddad', 'Dr. Bahaa El-Din', 'Dr. Gamal Anwar'
            ],
            '03': [
                'Prof. Dr. Farouk Ibrahim', 'Prof. Dr. Tarek Maged', 'Prof. Dr. Hossam Fahmy',
                'Dr. Walid Abdelmegid', 'Dr. Rania El-Masry', 'Dr.Amr El-Gohary', 'Dr. Yasser Fouad',
                'Dr. Dalia El-Sawy', 'Dr. Hazem El-Banna', 'Dr. Karim El-Shenawy'
            ]
        }
        # تصحيح بسيط في الأسماء لتكون إنجليزية بالكامل
        prof_names['01'][3] = 'Dr. Tamer Soliman'
        prof_names['02'][2] = 'Prof. Dr. Hatem El-Nahhas'
        prof_names['03'][5] = 'Dr. Amr El-Gohary'

        # 3. قوائم أسماء المعيدين المصريين (15 معيد لكل قسم)
        ta_names = {
            '01': [
                'Eng. Sara Mahmoud', 'Eng. Omar Reda', 'Eng. Nourhan Tبكر', 'Eng. Mostafa Adel', 'Eng. Mai Kassab',
                'Eng. Seif El-Din', 'Eng. Yasmin Hany', 'Eng. Ziad Mamdouh', 'Eng. Salma Ezzat', 'Eng. Hassan Shawky',
                'Eng. Reem Galal', 'Eng. Marwan Taha', 'Eng. Dina Helmy', 'Eng. Fady Nabil', 'Eng. Habiba Diaa'
            ],
            '02': [
                'Eng. Ahmed Samir', 'Eng. Nada El-wakil', 'Eng. Mahmoud Shaaban', 'Eng. Aya Metwally', 'Eng. Rami Gamal',
                'Eng. Bassant Magdy', 'Eng. Mohamed Rashad', 'Eng. Farah Hegazy', 'Eng. Eslam Zaki', 'Eng. Hagar Khamis',
                'Eng. Kareem Badawy', 'Eng. Menna Allah', 'Eng. Adel Emam', 'Eng. Rawan Sobhy', 'Eng. Sherif Mohsen'
            ],
            '03': [
                'Eng. Mariam Emad', 'Eng. Ahmed Khaled', 'Eng.Nour El-Hoda', 'Eng. Omar Abdelaziz', 'Eng.Heba Tarek',
                'Eng. Youssef Hany', 'Eng. Malak Hossam', 'Eng. Ali Zain', 'Eng. Jana Wael', 'Eng. Mostafa Bakr',
                'Eng. Toka Essam', 'Eng. Mazen Hesham', 'Eng. Laila Ashraf', 'Eng. Abdullah Salem', 'Eng. NadineSherif'
            ]
        }
        ta_names['01'][2] = 'Eng. Nourhan Bakr'
        ta_names['03'][2] = 'Eng. Nour El-Hoda'
        ta_names['03'][4] = 'Eng. Heba Tarek'
        ta_names['03'][14] = 'Eng. Nadine Sherif'

        for dept_code in ['01', '02', '03']:
            for i in range(10):
                doc_id = f"1{dept_code}{i+1:03d}"
                c.execute("INSERT OR IGNORE INTO users (university_id, name, email, password, role, department_code) VALUES (?, ?, ?, ?, 'Instructor', ?)",
                          (doc_id, prof_names[dept_code][i], f"{doc_id}@uni.edu", doc_id, dept_code))
            
            for i in range(15):
                ta_id = f"2{dept_code}{i+1:03d}"
                c.execute("INSERT OR IGNORE INTO users (university_id, name, email, password, role, department_code) VALUES (?, ?, ?, ?, 'Teaching Assistant', ?)",
                          (ta_id, ta_names[dept_code][i], f"{ta_id}@uni.edu", ta_id, dept_code))

        # 4. فريق العمل الأساسي في قسم علوم الحاسب (دفعة 2023)
        team_students = [
            ('2023030073', 'Yousef Mohamed Ahmed', '2023030073@uni.edu', '2023030073'),
            ('2023030071', 'Amr Adel Abdeen', '2023030071@uni.edu', '2023030071'),
            ('2023030083', 'Mohamed Ibrahim Mohamed', '2023030083@uni.edu', '2023030083'),
            ('2023030068', 'Norhan Emad Mohamed', '2023030068@uni.edu', '2023030068')
        ]
        for st_id, name, email, pwd in team_students:
            c.execute("INSERT OR IGNORE INTO users (university_id, name, email, password, role, department_code) VALUES (?, ?, ?, ?, 'Student', '03')",
                      (st_id, name, email, pwd))

        # 5. توليد أسماء طلاب مصرية حقيقية ثلاثية (100 طالب لكل قسم موزعين على 2022–2026)
        first_names = [
            'Ahmed', 'Mohamed', 'Mahmoud', 'Youssef', 'Omar', 'Ali', 'Mostafa', 'Khaled', 'Hassan', 'Ibrahim',
            'Ziad', 'Mazen', 'Seif', 'Kareem', 'Tarek', 'Amr', 'Rami', 'Fares', 'Bavly', 'Mina',
            'Nourhan', 'Mariam', 'Sara', 'Salma', 'Habiba', 'Aya', 'Nada', 'Farah', 'Malak', 'Jana',
            'Yasmin', 'Reem', 'Menna', 'Hagar', 'Dينا', 'Rana', 'Shahd', 'Laila', 'Nadine', 'Toka'
        ]
        first_names[34] = 'Dina'
        last_names = [
            'El-Sayed', 'Ibrahim', 'Mahmoud', 'Hassan', 'Abdelrahman', 'Adel', 'Sami', 'Kamal', 'Nabil', 'Fouad',
            'Gamal', 'Taha', 'Zaki', 'Mansour', 'Roshdy', 'Radwan', 'Kandil', 'Soliman', 'Hamdy', 'Shalaby',
            'Metwally', 'Hegazy', 'Badawy', 'El-Masry', 'El-Gوهري', 'El-Shazly', 'Kassab', 'Helmy', 'Ezzat', 'Salem'
        ]
        last_names[24] = 'El-Gohary'

        batches = [2022, 2023, 2024, 2025, 2026]
        idx_counter = 0
        for dept_code in ['01', '02', '03']:
            for year in batches:
                for i in range(1, 21):
                    st_uid = f"{year}{dept_code}{i:04d}"
                    if not c.execute("SELECT id FROM users WHERE university_id=?", (st_uid,)).fetchone():
                        fname = first_names[idx_counter % len(first_names)]
                        mname = first_names[(idx_counter * 3 + 7) % 20]  # اسم الأب من أسماء الذكور
                        lname = last_names[(idx_counter * 5 + 3) % len(last_names)]
                        full_egyptian_name = f"{fname} {mname} {lname}"
                        idx_counter += 1
                        c.execute("INSERT INTO users (university_id, name, email, password, role, department_code) VALUES (?, ?, ?, ?, 'Student', ?)",
                                  (st_uid, full_egyptian_name, f"{st_uid}@uni.edu", st_uid, dept_code))

        # 6. قوائم مقررات أكاديمية حقيقية (50 مادة لكل قسم)
        real_courses = {
            '03': [
                ('CSE232', 'Advanced Software Engineering', 'Software Architecture, Design Patterns & Testing'),
                ('CSE242', 'Distributed & Cloud Systems', 'Microservices, Docker & Scalable Cloud Computing'),
                ('CSE301', 'Artificial Intelligence', 'Search Algorithms, Knowledge Representation & Agents'),
                ('CSE101', 'Introduction to Computer Science', 'Fundamentals of Computing & Problem Solving'),
                ('CSE102', 'Structured Programming', 'Programming Fundamentals in C/C++'),
                ('CSE111', 'Object-Oriented Programming', 'Classes, Inheritance, Polymorphism & Java/C++'),
                ('CSE112', 'Data Structures & Algorithms', 'Trees, Graphs, Hashing & Complexity Analysis'),
                ('CSE201', 'Database Management Systems', 'Relational Models, SQL, Normalization & Indexing'),
                ('CSE202', 'Operating Systems', 'Process Scheduling, Memory Management & Concurrency'),
                ('CSE211', 'Computer Networks', 'TCP/IP Protocol Suite, Routing & Network Security'),
                ('CSE212', 'Computer Organization & Architecture', 'Digital Logic, Instruction Sets & Pipelining'),
                ('CSE221', 'Web Technologies & Full-Stack Dev', 'HTML5, CSS3, Modern JS Frameworks & REST APIs'),
                ('CSE222', 'Mobile Application Development', 'Cross-Platform & Native Mobile Architectures'),
                ('CSE302', 'Machine Learning', 'Supervised, Unsupervised Learning & Neural Models'),
                ('CSE303', 'Deep Learning & Neural Networks', 'CNNs, RNNs, Transformers & Representation Learning'),
                ('CSE304', 'Natural Language Processing', 'Text Processing, Embeddings & Large Language Models'),
                ('CSE305', 'Computer Vision & Image Processing', 'Feature Extraction, Object Detection & Segmentation'),
                ('CSE311', 'Cybersecurity Fundamentals', 'Threat Modeling, Defense Strategies & Auditing'),
                ('CSE312', 'Applied Cryptography', 'Symmetric/Asymmetric Ciphers, Hashing & PKI'),
                ('CSE313', 'Ethical Hacking & Penetration Testing', 'Vulnerability Assessment & Exploit Analysis'),
                ('CSE321', 'Software Testing & Quality Assurance', 'Unit Testing, TDD, CI/CD & Automated Verification'),
                ('CSE322', 'Agile & DevOps Engineering', 'Scrum, Kanban, Containers & Deployment Pipelines'),
                ('CSE331', 'Human-Computer Interaction', 'UI/UX Principles, Usability Testing & Prototyping'),
                ('CSE332', 'Computer Graphics & Visualization', '3D Rendering, Shaders & OpenGL Fundamentals'),
                ('CSE341', 'Internet of Things (IoT)', 'Embedded Sensors, MQTT & Edge Computing'),
                ('CSE342', 'Embedded Systems Design', 'Microcontrollers, Real-Time OS & Interfacing'),
                ('CSE351', 'Big Data Analytics', 'Hadoop, Spark, NoSQL & Data Warehousing'),
                ('CSE352', 'Data Mining & Business Intelligence', 'Pattern Discovery, Clustering & Association Rules'),
                ('CSE361', 'Compiler Design & Construction', 'Lexical Analysis, Parsing & Code Generation'),
                ('CSE362', 'Theory of Computation & Automata', 'Regular Languages, Context-Free Grammars & Turing Machines'),
                ('CSE401', 'Parallel & High-Performance Computing', 'Multi-threading, GPU Programming & CUDA'),
                ('CSE402', 'Blockchain & Decentralized Systems', 'Smart Contracts, Consensus Mechanisms & Web3'),
                ('CSE403', 'Quantum Computing Fundamentals', 'Qubits, Quantum Gates & Shor/Grover Algorithms'),
                ('CSE404', 'Bioinformatics & Computational Biology', 'Sequence Alignment & Genomic Data Analysis'),
                ('CSE405', 'Game Design & Engine Development', 'Physics Engines, AI in Games & Unity/Unreal'),
                ('CSE411', 'Network & Cloud Security', 'Firewalls, Zero-Trust Architecture & IAM'),
                ('CSE412', 'Digital Forensics & Incident Response', 'Evidence Recovery, Malware Analysis & Logs'),
                ('CSE421', 'Enterprise Systems Architecture', 'ERP Integration, SOA & Enterprise Patterns'),
                ('CSE422', 'Requirements Engineering', 'Elicitation, SRS Documentation & Traceability'),
                ('CSE423', 'Software Project Management', 'Cost Estimation, Risk Management & Agile Leadership'),
                ('CSE431', 'Robotics & Autonomous Systems', 'Kinematics, ROS & Path Planning'),
                ('CSE432', 'Reinforcement Learning', 'Markov Decision Processes, Q-Learning & Policy Gradients'),
                ('CSE441', 'Wireless & Mobile Networks', '5G/6G Architectures, Ad-Hoc & Sensor Networks'),
                ('CSE442', 'Information Retrieval & Search Engines', 'Indexing, PageRank & Vector Databases'),
                ('CSE451', 'Discrete Mathematics for CS', 'Logic, Set Theory, Combinatorics & Graph Theory'),
                ('CSE452', 'Linear Algebra & Optimization', 'Vector Spaces, Eigenvalues & Gradient Descent'),
                ('CSE453', 'Probability & Statistical Inference', 'Random Variables, Bayesian Inference & Hypothesis Testing'),
                ('CSE454', 'Numerical Computing Methods', 'Root Finding, Interpolation & Differential Equations'),
                ('CSE491', 'Graduation Project I', 'System Analysis, Research Proposal & Prototyping'),
                ('CSE492', 'Graduation Project II', 'Full System Implementation, Testing & Deployment')
            ],
            '02': [
                ('ENG101', 'Engineering Mathematics I', 'Calculus, Limits, Derivatives & Integration'),
                ('ENG102', 'Engineering Mathematics II', 'Multivariable Calculus & Differential Equations'),
                ('ENG103', 'Engineering Physics: Mechanics & Waves', 'Kinematics, Dynamics & Harmonic Motion'),
                ('ENG104', 'Engineering Chemistry', 'Thermochemistry, Electrochemistry & Materials'),
                ('ENG105', 'Engineering Drawing & CAD', 'Orthographic Projection, Isometric & AutoCAD'),
                ('ENG106', 'Statics & Rigid Body Mechanics', 'Equilibrium, Trusses, Frames & Moments of Inertia'),
                ('ENG107', 'Dynamics of Engineering Systems', 'Kinetics of Particles & Work-Energy Methods'),
                ('ENG201', 'Thermodynamics I', 'Laws of Thermodynamics, Entropy & Power Cycles'),
                ('ENG202', 'Fluid Mechanics', 'Fluid Statics, Bernoulli Equation & Pipe Flow'),
                ('ENG203', 'Strength of Materials', 'Stress, Strain, Torsion & Beam Bending'),
                ('ENG204', 'Materials Science & Metallurgy', 'Crystal Structures, Phase Diagrams & Alloys'),
                ('ENG205', 'Electrical Circuits Analysis I', 'DC/AC Circuits, Thevenin & Nodal Analysis'),
                ('ENG206', 'Electronic Devices & Circuits', 'Diodes, Transistors, Op-Amps & Amplifiers'),
                ('ENG207', 'Digital Logic Design', 'Boolean Algebra, Combinational & Sequential Circuits'),
                ('ENG208', 'Mechanical Vibrations', 'Free & Forced Damped Vibrations & Resonance'),
                ('ENG301', 'Heat & Mass Transfer', 'Conduction, Convection, Radiation & Heat Exchangers'),
                ('ENG302', 'Machine Design I', 'Fatigue, Shafts, Bearings, Gears & Fasteners'),
                ('ENG303', 'Manufacturing Processes', 'Casting, Forming, Machining & CNC Welding'),
                ('ENG304', 'Automatic Control Systems', 'PID Controllers, Root Locus & Bode Plots'),
                ('ENG305', 'Signals & Systems', 'Fourier, Laplace & Z-Transform Analysis'),
                ('ENG306', 'Electromagnetic Fields & Waves', 'Maxwell Equations, Transmission Lines & Antennas'),
                ('ENG307', 'Power Systems Engineering', 'Generation, Transmission, Load Flow & Faults'),
                ('ENG308', 'Electrical Machines & Drives', 'Transformers, Induction & Synchronous Motors'),
                ('ENG309', 'Power Electronics', 'Rectifiers, Inverters, Choppers & Motor Control'),
                ('ENG310', 'Structural Analysis I', 'Determinate & Indeterminate Beams and Frames'),
                ('ENG311', 'Reinforced Concrete Design I', 'Ultimate Strength Design of Slabs, Beams & Columns'),
                ('ENG312', 'Steel Structures Design', 'Tension, Compression Members & Welded Connections'),
                ('ENG313', 'Geotechnical Engineering & Soil Mechanics', 'Soil Classification, Compaction & Consolidation'),
                ('ENG314', 'Foundation Engineering', 'Shallow & Deep Foundations, Piles & Retaining Walls'),
                ('ENG315', 'Surveying & Geomatics', 'Leveling, Theodolite, Total Station & GIS'),
                ('ENG316', 'Transportation & Highway Engineering', 'Traffic Flow, Geometric & Pavement Design'),
                ('ENG317', 'Hydraulics & Open Channel Flow', 'Pumps, Turbines & Hydraulic Structures'),
                ('ENG318', 'Water Resources & Hydrology', 'Precipitation, Runoff, Groundwater & Dams'),
                ('ENG319', 'Environmental & Sanitary Engineering', 'Water Treatment & Wastewater Management'),
                ('ENG320', 'Construction Project Management', 'CPM, PERT, Scheduling & Cost Control'),
                ('ENG401', 'Mechatronics System Design', 'Sensors, Actuators, PLC & Microcontrollers'),
                ('ENG402', 'Robotics & Industrial Automation', 'Manipulators, Trajectory & Industrial Control'),
                ('ENG403', 'Renewable Energy Systems', 'Solar PV, Wind Turbines & Grid Integration'),
                ('ENG404', 'Internal Combustion Engines', 'Spark & Compression Ignition & Emissions'),
                ('ENG405', 'Refrigeration & Air Conditioning (HVAC)', 'Vapor Compression, Psychrometrics & Duct Design'),
                ('ENG406', 'Finite Element Analysis (FEA)', 'Stiffness Matrix, Meshing & Structural Simulation'),
                ('ENG407', 'Computational Fluid Dynamics (CFD)', 'Navier-Stokes Discretization & Turbulence'),
                ('ENG408', 'Digital Signal Processing (DSP)', 'FIR/IIR Filters, FFT & Spectral Analysis'),
                ('ENG409', 'Telecommunications & Wireless Systems', 'Modulation, Multiplexing & Cellular Networks'),
                ('ENG410', 'VLSI & Integrated Circuit Design', 'CMOS Technology, Layout & Verilog/VHDL'),
                ('ENG411', 'Architectural Design & Building Tech', 'Sustainable Architecture & Building Codes'),
                ('ENG412', 'Engineering Economy & Feasibility', 'Time Value of Money, NPV, IRR & Depreciation'),
                ('ENG413', 'Industrial Safety & Quality Engineering', 'Six Sigma, ISO Standards & Hazard Control'),
                ('ENG491', 'Engineering Capstone Project I', 'Preliminary Design, Modeling & Specifications'),
                ('ENG492', 'Engineering Capstone Project II', 'Prototype Fabrication, Testing & Final Report')
            ],
            '01': [
                ('BUS101', 'Principles of Management', 'Planning, Organizing, Leading & Controlling'),
                ('BUS102', 'Principles of Microeconomics', 'Supply, Demand, Elasticity & Market Structures'),
                ('BUS103', 'Principles of Macroeconomics', 'GDP, Inflation, Fiscal & Monetary Policies'),
                ('BUS104', 'Financial Accounting I', 'Accounting Cycle, Journal Entries & Financial Statements'),
                ('BUS105', 'Financial Accounting II', 'Assets, Liabilities, Equity & Cash Flow Statements'),
                ('BUS106', 'Principles of Marketing', 'Marketing Mix (4Ps), Segmentation & Positioning'),
                ('BUS107', 'Business Communication Skills', 'Corporate Writing, Presentations & Negotiation'),
                ('BUS108', 'Business Mathematics & Statistics', 'Probability, Regression & Quantitative Analysis'),
                ('BUS201', 'Managerial Accounting', 'Cost Behavior, Budgeting & Variance Analysis'),
                ('BUS202', 'Corporate Finance', 'Capital Budgeting, Cost of Capital & Valuation'),
                ('BUS203', 'Organizational Behavior', 'Motivation, Leadership, Team Dynamics & Culture'),
                ('BUS204', 'Human Resource Management', 'Recruitment, Training, Performance & Compensation'),
                ('BUS205', 'Operations & Supply Chain Management', 'Inventory Control, Lean Operations & Logistics'),
                ('BUS206', 'Business Law & Corporate Ethics', 'Commercial Contracts, Intellectual Property & CSR'),
                ('BUS207', 'Management Information Systems (MIS)', 'Enterprise Systems, ERP, CRM & Digital Transformation'),
                ('BUS208', 'Consumer Behavior', 'Psychological & Social Factors in Buying Decisions'),
                ('BUS301', 'Strategic Management', 'SWOT, Porter Five Forces & Competitive Advantage'),
                ('BUS302', 'Investment Analysis & Portfolio Mgmt', 'Stocks, Bonds, CAPM & Risk Diversification'),
                ('BUS303', 'Financial Markets & Institutions', 'Central Banking, Commercial Banks & Capital Markets'),
                ('BUS304', 'Digital & Social Media Marketing', 'SEO, SEM, Content Strategy & Analytics'),
                ('BUS305', 'Marketing Research & Analytics', 'Survey Design, Data Collection & SPSS Analysis'),
                ('BUS306', 'International Business Management', 'Globalization, FDI, Trade Policies & Multinationals'),
                ('BUS307', 'Entrepreneurship & Small Business', 'Business Model Canvas, Pitching & Venture Capital'),
                ('BUS308', 'Project Management Professional', 'Project Lifecycle, Scope, Risk & Agile Delivery'),
                ('BUS309', 'Total Quality Management (TQM)', 'Continuous Improvement, Kaizen & Service Quality'),
                ('BUS310', 'Cost Accounting Systems', 'Job Order, Process Costing & Activity-Based Costing'),
                ('BUS311', 'Auditing & Assurance Services', 'Internal Controls, Audit Evidence & Reporting'),
                ('BUS312', 'Taxation & Zakat Accounting', 'Corporate Tax, Income Tax & Value Added Tax'),
                ('BUS313', 'Public Relations & Brand Management', 'Brand Equity, Crisis Management & Corporate Identity'),
                ('BUS314', 'Sales Management & Personal Selling', 'Sales Force Automation, B2B Selling & CRM'),
                ('BUS315', 'E-Commerce & Digital Business Models', 'Online Marketplaces, FinTech & Digital Payments'),
                ('BUS316', 'Business Analytics & Data Visualization', 'Power BI, Tableau & Predictive Business Modeling'),
                ('BUS317', 'Quantitative Methods for Decision Making', 'Linear Programming, Simulation & Game Theory'),
                ('BUS318', 'Risk Management & Insurance', 'Enterprise Risk, Hedging, Derivatives & Underwriting'),
                ('BUS319', 'Real Estate Finance & Investment', 'Property Valuation, Mortgages & REITs'),
                ('BUS320', 'Hospitality & Tourism Management', 'Service Operations, Event Management & Marketing'),
                ('BUS401', 'Corporate Governance & Compliance', 'Board Structure, Shareholder Rights & Transparency'),
                ('BUS402', 'Mergers, Acquisitions & Restructuring', 'Valuation, Due Diligence & LBOs'),
                ('BUS403', 'International Finance & Forex', 'Exchange Rates, Balance of Payments & Currency Risk'),
                ('BUS404', 'Islamic Banking & Finance', 'Murabaha, Sukuk, Takaful & Sharia Compliance'),
                ('BUS405', 'Talent Acquisition & Organizational Dev', 'Change Management, Succession Planning & HR Analytics'),
                ('BUS406', 'Global Supply Chain & Procurement', 'Strategic Sourcing, Customs & Distribution Networks'),
                ('BUS407', 'Feasibility Studies & Project Evaluation', 'Market, Technical & Financial Viability Analysis'),
                ('BUS408', 'Leadership & Executive Decision Making', 'Emotional Intelligence, Crisis Leadership & Strategy'),
                ('BUS409', 'Healthcare Administration & Economics', 'Hospital Management, Health Policy & Quality'),
                ('BUS410', 'Behavioral Economics & Finance', 'Cognitive Biases, Heuristics & Market Anomalies'),
                ('BUS411', 'Financial Modeling Using Excel', 'DCF Valuation, Sensitivity & Scenario Modeling'),
                ('BUS412', 'Sustainable Business & Green Economy', 'ESG Reporting, Carbon Footprint & Circular Economy'),
                ('BUS491', 'Business Graduation Project I', 'Industry Research, Case Study & Strategic Plan'),
                ('BUS492', 'Business Graduation Project II', 'Financial Implementation & Final Defense')
            ]
        }

        for dept_code in ['01', '02', '03']:
            dept_instructors = c.execute("SELECT id FROM users WHERE role='Instructor' AND department_code=?", (dept_code,)).fetchall()
            for idx, (c_code, c_title, c_desc) in enumerate(real_courses[dept_code]):
                inst_id = dept_instructors[idx % len(dept_instructors)]["id"] if dept_instructors else 2
                c.execute("INSERT OR IGNORE INTO courses (code, title, description, credit_hours, department_code, instructor_id) VALUES (?, ?, ?, 3, ?, ?)",
                          (c_code, c_title, c_desc, dept_code, inst_id))

        # 7. تسجيل فريق العمل الأساسي في مقررات علوم الحاسب الأساسية
        cs_courses = c.execute("SELECT id FROM courses WHERE department_code='03' LIMIT 5").fetchall()
        team_member_rows = c.execute("SELECT id FROM users WHERE university_id IN ('2023030073', '2023030071', '2023030083', '2023030068')").fetchall()
        for student in team_member_rows:
            for course in cs_courses:
                c.execute("INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)", (student["id"], course["id"]))

        # 8. إضافة تكليف حقيقي في أول مقرر علوم حاسب
        cse232_row = c.execute("SELECT id FROM courses WHERE code='CSE232'").fetchone()
        if cse232_row:
            c.execute("INSERT INTO assignments (title, instructions, deadline, course_id) VALUES ('Software Requirements Specification (SRS)', 'Submit complete UML diagrams (Use Case, Class, Sequence) and SRS documentation.', '2026-12-15', ?)", (cse232_row["id"],))

    conn.commit()
    conn.close()

init_db()

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"].strip()
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE (email=? OR university_id=?) AND password=?", (email, email, password)).fetchone()
        conn.close()
        if user:
            session["user_id"] = user["id"]
            session["uni_id"] = user["university_id"]
            session["name"] = user["name"]
            session["email"] = user["email"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for("dashboard"))
        return render_template("login.html", error="Invalid University ID/Email or Password!")
    return render_template("login.html")

@app.route("/change_password", methods=["POST"])
def change_password():
    if "user_id" not in session: return redirect(url_for("login"))
    new_pass = request.form["new_password"].strip()
    conn = get_db()
    conn.execute("UPDATE users SET password=? WHERE id=?", (new_pass, session["user_id"]))
    conn.commit()
    conn.close()
    flash("Password updated successfully!", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/admin_change_password", methods=["POST"])
def admin_change_password():
    if session.get("role") != "Admin": abort(403)
    uid = request.form["user_id"]
    new_pass = request.form["new_password"].strip()
    conn = get_db()
    conn.execute("UPDATE users SET password=? WHERE id=?", (new_pass, uid))
    conn.commit()
    conn.close()
    flash("User password updated successfully by Admin!", "success")
    return redirect(url_for("dashboard"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session: return redirect(url_for("login"))
    role = session["role"]
    conn = get_db()

    if role == "Admin":
        instructors = conn.execute("SELECT * FROM users WHERE role='Instructor'").fetchall()
        tas = conn.execute("SELECT * FROM users WHERE role='Teaching Assistant'").fetchall()
        students = conn.execute("SELECT * FROM users WHERE role='Student'").fetchall()
        courses = conn.execute('''
            SELECT c.*, u.name as instructor_name,
            (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id) as student_count,
            (SELECT GROUP_CONCAT(st.name, ', ') FROM enrollments e JOIN users st ON e.student_id = st.id WHERE e.course_id = c.id) as enrolled_names
            FROM courses c LEFT JOIN users u ON c.instructor_id = u.id
        ''').fetchall()
        total_enrollments = conn.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0]
        conn.close()
        return render_template("admin.html", instructors=instructors, tas=tas, students=students, courses=courses, total_enrollments=total_enrollments)

    elif role in ["Instructor", "Teaching Assistant"]:
        courses = conn.execute('SELECT c.*, (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id) as student_count FROM courses c WHERE c.instructor_id=?', (session["user_id"],)).fetchall()
        materials = conn.execute("SELECT * FROM materials").fetchall()
        assignments = conn.execute("SELECT * FROM assignments").fetchall()
        submissions = conn.execute('''
            SELECT s.*, a.title as assignment_title, a.course_id, u.name as student_name, u.university_id as student_uni_id
            FROM submissions s JOIN assignments a ON s.assignment_id = a.id JOIN users u ON s.student_id = u.id
        ''').fetchall()
        conn.close()
        return render_template("instructor.html", courses=courses, materials=materials, assignments=assignments, submissions=submissions)

    elif role == "Student":
        courses = conn.execute('''
            SELECT c.*, u.name as instructor_name FROM courses c
            JOIN enrollments e ON c.id = e.course_id LEFT JOIN users u ON c.instructor_id = u.id WHERE e.student_id = ?
        ''', (session["user_id"],)).fetchall()
        materials = conn.execute("SELECT * FROM materials").fetchall()
        assignments = conn.execute("SELECT * FROM assignments").fetchall()
        my_submissions = conn.execute("SELECT * FROM submissions WHERE student_id=?", (session["user_id"],)).fetchall()
        conn.close()
        return render_template("student.html", courses=courses, materials=materials, assignments=assignments, my_submissions=my_submissions)

@app.route("/admin/add_user", methods=["POST"])
def add_user():
    if session.get("role") != "Admin": abort(403)
    uni_id = request.form["university_id"].strip()
    name = request.form["name"].strip()
    role = request.form["role"].strip()
    
    dept = "03"
    if len(uni_id) >= 6:
        if uni_id.startswith("1") or uni_id.startswith("2"):
            dept = uni_id[1:3]
        else:
            dept = uni_id[4:6]

    email = request.form.get("email", "").strip() or f"{uni_id}@uni.edu"
    password = request.form.get("password", "").strip() or uni_id
    
    conn = get_db()
    try:
        conn.execute("INSERT INTO users (university_id, name, email, password, role, department_code) VALUES (?, ?, ?, ?, ?, ?)",
                     (uni_id, name, email, password, role, dept))
        conn.commit()
        flash(f"User created successfully! Email: {email} | Password: {password}", "success")
    except sqlite3.IntegrityError:
        flash("Error: University ID or Email already exists!", "danger")
    conn.close()
    return redirect(url_for("dashboard"))

@app.route("/admin/delete_user/<int:uid>")
def delete_user(uid):
    if session.get("role") != "Admin": abort(403)
    conn = get_db()
    conn.execute("DELETE FROM users WHERE id=?", (uid,))
    conn.execute("DELETE FROM enrollments WHERE student_id=?", (uid,))
    conn.commit()
    conn.close()
    flash("User removed.", "warning")
    return redirect(url_for("dashboard"))

@app.route("/admin/add_course", methods=["POST"])
def add_course():
    if session.get("role") != "Admin": abort(403)
    conn = get_db()
    conn.execute("INSERT INTO courses (code, title, description, credit_hours, department_code, instructor_id) VALUES (?, ?, ?, ?, ?, ?)",
                 (request.form["code"], request.form["title"], request.form["description"], request.form["credit_hours"], request.form["department_code"], request.form["instructor_id"]))
    conn.commit()
    conn.close()
    flash("Course created successfully!", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/edit_course/<int:cid>", methods=["POST"])
def edit_course(cid):
    if session.get("role") != "Admin": abort(403)
    conn = get_db()
    conn.execute("UPDATE courses SET code=?, title=?, description=?, credit_hours=? WHERE id=?",
                 (request.form["code"], request.form["title"], request.form["description"], request.form["credit_hours"], cid))
    conn.commit()
    conn.close()
    flash("Course updated successfully!", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/delete_course/<int:cid>")
def delete_course(cid):
    if session.get("role") != "Admin": abort(403)
    conn = get_db()
    conn.execute("DELETE FROM courses WHERE id=?", (cid,))
    conn.execute("DELETE FROM enrollments WHERE course_id=?", (cid,))
    conn.commit()
    conn.close()
    flash("Course deleted.", "warning")
    return redirect(url_for("dashboard"))

@app.route("/admin/enroll", methods=["POST"])
def enroll():
    if session.get("role") != "Admin": abort(403)
    conn = get_db()
    try:
        conn.execute("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)", (request.form["student_id"], request.form["course_id"]))
        conn.commit()
        flash("Student enrolled successfully!", "success")
    except sqlite3.IntegrityError:
        flash("Student already enrolled in this course!", "info")
    conn.close()
    return redirect(url_for("dashboard"))

@app.route("/instructor/upload_material", methods=["POST"])
def upload_material():
    if session.get("role") not in ["Instructor", "Teaching Assistant"]: abort(403)
    f = request.files["file"]
    if f and f.filename:
        fname = secure_filename(f.filename)
        f.save(os.path.join(app.config["UPLOAD_FOLDER"], fname))
        conn = get_db()
        conn.execute("INSERT INTO materials (title, filename, upload_date, course_id) VALUES (?, ?, ?, ?)",
                     (request.form["title"], fname, datetime.now().strftime("%Y-%m-%d"), request.form["course_id"]))
        conn.commit()
        conn.close()
        flash("Material uploaded (View-Only)!", "success")
    return redirect(url_for("dashboard"))

@app.route("/instructor/delete_material/<int:mid>")
def delete_material(mid):
    if session.get("role") not in ["Instructor", "Teaching Assistant"]: abort(403)
    conn = get_db()
    conn.execute("DELETE FROM materials WHERE id=?", (mid,))
    conn.commit()
    conn.close()
    flash("Material deleted.", "warning")
    return redirect(url_for("dashboard"))

@app.route("/instructor/add_assignment", methods=["POST"])
def add_assignment():
    if session.get("role") not in ["Instructor", "Teaching Assistant"]: abort(403)
    fname = None
    if "file" in request.files:
        f = request.files["file"]
        if f and f.filename:
            fname = secure_filename(f.filename)
            f.save(os.path.join(app.config["UPLOAD_FOLDER"], fname))
    conn = get_db()
    conn.execute("INSERT INTO assignments (title, instructions, filename, deadline, course_id) VALUES (?, ?, ?, ?, ?)",
                 (request.form["title"], request.form.get("instructions", ""), fname, request.form["deadline"], request.form["course_id"]))
    conn.commit()
    conn.close()
    flash("Assignment published successfully!", "success")
    return redirect(url_for("dashboard"))

@app.route("/instructor/delete_assignment/<int:aid>")
def delete_assignment(aid):
    if session.get("role") not in ["Instructor", "Teaching Assistant"]: abort(403)
    conn = get_db()
    conn.execute("DELETE FROM assignments WHERE id=?", (aid,))
    conn.execute("DELETE FROM submissions WHERE assignment_id=?", (aid,))
    conn.commit()
    conn.close()
    flash("Assignment deleted.", "warning")
    return redirect(url_for("dashboard"))

@app.route("/instructor/grade", methods=["POST"])
def grade():
    if session.get("role") not in ["Instructor", "Teaching Assistant"]: abort(403)
    conn = get_db()
    conn.execute("UPDATE submissions SET score=?, feedback=? WHERE id=?", (request.form["score"], request.form["feedback"], request.form["submission_id"]))
    conn.commit()
    conn.close()
    flash("Grade saved!", "success")
    return redirect(url_for("dashboard"))

@app.route("/student/submit", methods=["POST"])
def submit_assignment():
    if session.get("role") != "Student": abort(403)
    f = request.files["file"]
    if f and f.filename:
        fname = secure_filename(f.filename)
        f.save(os.path.join(app.config["UPLOAD_FOLDER"], fname))
        conn = get_db()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        existing = conn.execute("SELECT id FROM submissions WHERE assignment_id=? AND student_id=?", (request.form["assignment_id"], session["user_id"])).fetchone()
        if existing:
            conn.execute("UPDATE submissions SET filename=?, submitted_at=? WHERE id=?", (fname, now_str, existing["id"]))
        else:
            conn.execute("INSERT INTO submissions (assignment_id, student_id, filename, submitted_at) VALUES (?, ?, ?, ?)",
                         (request.form["assignment_id"], session["user_id"], fname, now_str))
        conn.commit()
        conn.close()
        flash("Solution submitted!", "success")
    return redirect(url_for("dashboard"))

@app.route("/view_material/<int:mat_id>")
def view_material(mat_id):
    if "user_id" not in session: return redirect(url_for("login"))
    conn = get_db()
    material = conn.execute('SELECT m.*, c.title as course_title, c.code as course_code FROM materials m JOIN courses c ON m.course_id = c.id WHERE m.id=?', (mat_id,)).fetchone()
    if not material: abort(404)
    if session["role"] == "Student":
        enrolled = conn.execute("SELECT * FROM enrollments WHERE student_id=? AND course_id=?", (session["user_id"], material["course_id"])).fetchone()
        if not enrolled:
            conn.close()
            return "Access Denied!", 403
    conn.close()
    return render_template("viewer.html", material=material)

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    if "user_id" not in session: abort(403)
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

if __name__ == "__main__":
    app.run(debug=True)