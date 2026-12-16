"""
Generates SETUP_GUIDE.pdf — how to migrate the database and start the server.

Run with:  python generate_setup_guide.py

Uses Segoe UI / Consolas when available (so the peso sign and arrows render),
and falls back to the built-in core fonts with ASCII-safe text otherwise.
"""
import os
import sys
from datetime import date

from fpdf import FPDF

OUTPUT = 'SETUP_GUIDE.pdf'

# --- Project palette (matches static/css/main.css) ---
NAVY = (12, 35, 64)
NAVY_LIGHT = (29, 58, 96)
CRIMSON = (138, 21, 37)
GOLD = (209, 161, 35)
INK = (28, 36, 52)
INK_SOFT = (64, 78, 103)
INK_MUTED = (122, 139, 158)
RULE = (209, 220, 232)
SURFACE = (244, 246, 249)
CODE_BG = (12, 35, 64)
CODE_FG = (232, 238, 246)
NOTE_BG = (227, 242, 253)
NOTE_EDGE = (13, 71, 161)
WARN_BG = (255, 243, 224)
WARN_EDGE = (179, 84, 0)

FONT_DIR = r'C:\Windows\Fonts'
BODY = 'Body'
MONO = 'Mono'


def font_file(name):
    path = os.path.join(FONT_DIR, name)
    return path if os.path.exists(path) else None


class Guide(FPDF):
    def __init__(self):
        super().__init__(orientation='P', unit='mm', format='A4')
        self.unicode = False
        self.set_margins(18, 20, 18)
        self.set_auto_page_break(True, margin=20)
        self._register_fonts()

    def _register_fonts(self):
        regular = font_file('segoeui.ttf')
        bold = font_file('segoeuib.ttf')
        mono = font_file('consola.ttf')
        mono_b = font_file('consolab.ttf')
        if regular and bold and mono and mono_b:
            self.add_font(BODY, '', regular)
            self.add_font(BODY, 'B', bold)
            self.add_font(MONO, '', mono)
            self.add_font(MONO, 'B', mono_b)
            self.unicode = True
        else:
            # Core fonts: latin-1 only, so text gets sanitized in `t()`.
            self.body_alias, self.mono_alias = 'Helvetica', 'Courier'

    def face(self, mono=False):
        if self.unicode:
            return MONO if mono else BODY
        return 'Courier' if mono else 'Helvetica'

    def t(self, text):
        """Sanitize non-latin-1 characters when running on core fonts."""
        if self.unicode:
            return text
        for src, dst in (
            ('\u20b1', 'PHP '), ('\u2192', '->'), ('\u2014', '-'), ('\u2013', '-'),
            ('\u2019', "'"), ('\u2018', "'"), ('\u201c', '"'), ('\u201d', '"'),
            ('\u00b7', '*'), ('\u2713', 'v'), ('\u2022', '-'),
        ):
            text = text.replace(src, dst)
        return text.encode('latin-1', 'replace').decode('latin-1')

    # --- page furniture ---
    def header(self):
        if self.page_no() == 1:
            return
        self.set_font(self.face(), '', 7.5)
        self.set_text_color(*INK_MUTED)
        self.cell(0, 5, self.t('Barangay Connect \u00b7 Setup Guide'), align='L')
        self.set_xy(self.w - self.r_margin - 60, self.t_margin - 5)
        self.cell(60, 5, self.t('Database migration & running the server'), align='R')
        self.set_draw_color(*RULE)
        self.set_line_width(0.2)
        self.line(self.l_margin, 16, self.w - self.r_margin, 16)
        self.set_y(21)

    def footer(self):
        self.set_y(-15)
        self.set_draw_color(*RULE)
        self.set_line_width(0.2)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.set_y(-12)
        self.set_font(self.face(), '', 7.5)
        self.set_text_color(*INK_MUTED)
        self.cell(0, 5, self.t('Barangay Connect \u2014 Django 5.2 \u00b7 SQLite'), align='L')
        self.set_xy(self.w - self.r_margin - 40, self.get_y())
        self.cell(40, 5, self.t('Page %d' % self.page_no()), align='R')

    # --- blocks ---
    def space(self, h=3):
        self.ln(h)

    def need(self, h):
        """Start a new page if `h` mm will not fit."""
        if self.get_y() + h > self.h - self.b_margin:
            self.add_page()

    def title_block(self, title, subtitle, meta):
        self.set_fill_color(*NAVY)
        self.rect(0, 0, self.w, 52, 'F')
        self.set_fill_color(*GOLD)
        self.rect(0, 52, self.w, 1.4, 'F')

        self.set_xy(self.l_margin, 16)
        self.set_font(self.face(), 'B', 23)
        self.set_text_color(255, 255, 255)
        self.cell(0, 10, self.t(title), new_x='LMARGIN', new_y='NEXT')

        self.set_x(self.l_margin)
        self.set_font(self.face(), '', 11)
        self.set_text_color(200, 213, 230)
        self.cell(0, 7, self.t(subtitle), new_x='LMARGIN', new_y='NEXT')

        self.set_x(self.l_margin)
        self.set_font(self.face(), '', 8.5)
        self.set_text_color(160, 180, 205)
        self.cell(0, 6, self.t(meta), new_x='LMARGIN', new_y='NEXT')

        self.set_y(62)

    def h2(self, text):
        self.need(24)
        self.space(4)
        y = self.get_y()
        self.set_fill_color(*CRIMSON)
        self.rect(self.l_margin, y + 1.2, 2.2, 6.4, 'F')
        self.set_xy(self.l_margin + 5, y)
        self.set_font(self.face(), 'B', 13)
        self.set_text_color(*NAVY)
        self.multi_cell(0, 8, self.t(text), new_x='LMARGIN', new_y='NEXT')
        self.space(1.5)

    def step(self, number, text):
        self.need(26)
        self.space(4)
        y = self.get_y()
        d = 8.0
        self.set_fill_color(*NAVY)
        self.ellipse(self.l_margin, y, d, d, 'F')
        self.set_xy(self.l_margin, y + 0.2)
        self.set_font(self.face(), 'B', 10)
        self.set_text_color(255, 255, 255)
        self.cell(d, d - 0.4, str(number), align='C')

        self.set_xy(self.l_margin + d + 3.5, y + 0.2)
        self.set_font(self.face(), 'B', 13)
        self.set_text_color(*NAVY)
        self.multi_cell(0, 7.6, self.t(text), new_x='LMARGIN', new_y='NEXT')
        self.space(2)

    def para(self, text):
        self.set_font(self.face(), '', 9.8)
        self.set_text_color(*INK)
        self.multi_cell(0, 5.4, self.t(text), new_x='LMARGIN', new_y='NEXT')
        self.space(2)

    def small(self, text):
        self.set_font(self.face(), '', 8.6)
        self.set_text_color(*INK_SOFT)
        self.multi_cell(0, 4.8, self.t(text), new_x='LMARGIN', new_y='NEXT')
        self.space(2)

    def bullets(self, items):
        self.set_font(self.face(), '', 9.8)
        avail = self.w - self.l_margin - self.r_margin
        for item in items:
            self.need(9)
            y = self.get_y()
            self.set_fill_color(*GOLD)
            self.ellipse(self.l_margin + 1.4, y + 2.1, 1.5, 1.5, 'F')
            self.set_xy(self.l_margin + 6, y)
            self.set_text_color(*INK)
            self.multi_cell(avail - 6, 5.2, self.t(item), new_x='LMARGIN', new_y='NEXT')
            self.space(0.8)
        self.space(1.5)

    def code(self, lines, caption=None, dark=True):
        if isinstance(lines, str):
            lines = [lines]
        line_h = 5.0
        pad = 3.4
        cap_h = 5.0 if caption else 0
        block_h = pad * 2 + line_h * len(lines)
        self.need(block_h + cap_h + 4)

        if caption:
            self.set_font(self.face(), 'B', 7.6)
            self.set_text_color(*INK_MUTED)
            self.cell(0, cap_h, self.t(caption.upper()), new_x='LMARGIN', new_y='NEXT')

        x, y = self.l_margin, self.get_y()
        width = self.w - self.l_margin - self.r_margin
        if dark:
            self.set_fill_color(*CODE_BG)
            self.rect(x, y, width, block_h, 'F')
            self.set_fill_color(*GOLD)
            self.rect(x, y, 1.6, block_h, 'F')
            fg = CODE_FG
        else:
            self.set_fill_color(*SURFACE)
            self.rect(x, y, width, block_h, 'F')
            self.set_draw_color(*RULE)
            self.set_line_width(0.2)
            self.rect(x, y, width, block_h, 'D')
            fg = INK

        self.set_font(self.face(mono=True), '', 8.6)
        self.set_text_color(*fg)
        ty = y + pad
        for line in lines:
            self.set_xy(x + 5.5, ty)
            self.cell(width - 8, line_h, self.t(line))
            ty += line_h
        self.set_y(y + block_h)
        self.space(3)

    def callout(self, label, text, kind='note'):
        bg, edge = (NOTE_BG, NOTE_EDGE) if kind == 'note' else (WARN_BG, WARN_EDGE)
        width = self.w - self.l_margin - self.r_margin
        inner = width - 10

        # Measure first so the panel is never split across a page.
        self.set_font(self.face(), '', 9.0)
        lines = self.multi_cell(inner, 4.9, self.t(text), dry_run=True, output='LINES')
        body_h = 4.9 * max(1, len(lines))
        block_h = body_h + 11
        self.need(block_h + 3)

        x, y = self.l_margin, self.get_y()
        self.set_fill_color(*bg)
        self.rect(x, y, width, block_h, 'F')
        self.set_fill_color(*edge)
        self.rect(x, y, 1.8, block_h, 'F')

        self.set_xy(x + 5.5, y + 2.2)
        self.set_font(self.face(), 'B', 8.0)
        self.set_text_color(*edge)
        self.cell(inner, 4.4, self.t(label.upper()), new_x='LMARGIN', new_y='NEXT')

        self.set_xy(x + 5.5, y + 6.8)
        self.set_font(self.face(), '', 9.0)
        self.set_text_color(*INK)
        self.multi_cell(inner, 4.9, self.t(text))
        self.set_y(y + block_h)
        self.space(3.5)

    def table(self, headers, rows, widths, mono_cols=()):
        total = self.w - self.l_margin - self.r_margin
        w = [total * f for f in widths]
        row_h = 5.2

        self.need(row_h * 2 + 6)
        # Header
        self.set_font(self.face(), 'B', 8.2)
        self.set_fill_color(*NAVY)
        self.set_text_color(255, 255, 255)
        for i, head in enumerate(headers):
            self.cell(w[i], 6.6, '  ' + self.t(head), fill=True)
        self.ln(6.6)

        # Body
        for n, row in enumerate(rows):
            heights = []
            for i, cell in enumerate(row):
                self.set_font(self.face(mono=(i in mono_cols)), '', 8.4)
                lines = self.multi_cell(
                    w[i] - 4, row_h, self.t(str(cell)), dry_run=True, output='LINES'
                )
                heights.append(row_h * max(1, len(lines)))
            h = max(heights) + 1.6
            self.need(h)

            y = self.get_y()
            if n % 2 == 0:
                self.set_fill_color(*SURFACE)
                self.rect(self.l_margin, y, total, h, 'F')

            x = self.l_margin
            for i, cell in enumerate(row):
                self.set_font(self.face(mono=(i in mono_cols)), '', 8.4)
                self.set_text_color(*(NAVY if i == 0 else INK))
                self.set_xy(x + 2, y + 0.8)
                self.multi_cell(w[i] - 4, row_h, self.t(str(cell)))
                x += w[i]

            self.set_draw_color(*RULE)
            self.set_line_width(0.15)
            self.line(self.l_margin, y + h, self.l_margin + total, y + h)
            self.set_y(y + h)
        self.space(3.5)


def build():
    pdf = Guide()
    pdf.add_page()

    pdf.title_block(
        'Barangay Connect \u2014 Setup Guide',
        'Migrate the database, then start the server',
        'Django 5.2 \u00b7 SQLite \u00b7 Windows PowerShell \u00b7 Generated %s'
        % date.today().strftime('%d %B %Y'),
    )

    # ---------------------------------------------------------------- short
    pdf.h2('The short version')
    pdf.para(
        'If you just want it running, these five commands do it. Every step is '
        'explained in detail further down.'
    )
    pdf.code([
        'cd D:\\prof6',
        '.\\venv\\Scripts\\Activate.ps1      # 1. activate the environment',
        'pip install -r requirements.txt     # 2. install dependencies',
        'python manage.py migrate            # 3. build the database',
        'python manage.py createsuperuser    # 4. make your admin login',
        'python manage.py runserver          # 5. start the server',
    ], caption='PowerShell, from the project folder')
    pdf.para('Then open http://127.0.0.1:8000/ in your browser.')

    # ------------------------------------------------------------- database
    pdf.h2('What database does this use?')
    pdf.para(
        'SQLite \u2014 and you do not need to install anything for it. SQLite keeps the '
        'entire database in one ordinary file, db.sqlite3, in the project folder. There '
        'is no separate database server to start, no username, and no password.'
    )
    pdf.para(
        'The project picks its database automatically. In barangay_system/settings.py '
        'there is a check: if DB_HOST is set in your .env file, Django connects to '
        'Supabase PostgreSQL; if DB_HOST is empty or missing, Django uses SQLite. Your '
        '.env has no DB_HOST, so you are on SQLite.'
    )
    pdf.table(
        ['Setting', 'Value'],
        [
            ['Engine', 'django.db.backends.sqlite3'],
            ['Database file', 'D:\\prof6\\db.sqlite3'],
            ['Server needed', 'None \u2014 SQLite is just a file'],
            ['Switches to PostgreSQL', 'Only when DB_HOST is set in .env (see the appendix)'],
        ],
        [0.30, 0.70],
        mono_cols=(1,),
    )
    pdf.callout(
        'The database file is your data',
        'db.sqlite3 holds every complaint, announcement, budget line and project. '
        'Copy that one file to back everything up. Delete it and you lose everything, '
        'so do not delete it unless you deliberately want to start over.',
        kind='warn',
    )

    # ---------------------------------------------------------- prereqs
    pdf.h2('Before you start')
    pdf.bullets([
        'Python 3.10 or newer installed. This project is running on Python 3.11.',
        'The virtual environment folder venv\\ already exists in the project, so you '
        'do not need to create it.',
        'Windows PowerShell, opened in the project folder (D:\\prof6).',
    ])

    # -------------------------------------------------------------- step 1
    pdf.step(1, 'Activate the virtual environment')
    pdf.para(
        'The virtual environment holds this project\u2019s own copies of Django and every '
        'other package, kept separate from the rest of your computer. Activate it first, '
        'every time you work on the project.'
    )
    pdf.code([
        'cd D:\\prof6',
        '.\\venv\\Scripts\\Activate.ps1',
    ])
    pdf.para(
        'You will know it worked because your prompt gains a (venv) prefix. Everything '
        'after this point assumes the environment is active.'
    )
    pdf.callout(
        'If PowerShell refuses to run the script',
        'A message about "running scripts is disabled on this system" means PowerShell\u2019s '
        'execution policy is blocking it. Allow it for this window only, then activate '
        'again:  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass',
    )

    # -------------------------------------------------------------- step 2
    pdf.step(2, 'Install the dependencies')
    pdf.para(
        'This reads requirements.txt and installs Django and the other packages the '
        'project needs. If they are already installed, pip simply confirms that and '
        'finishes quickly.'
    )
    pdf.code('pip install -r requirements.txt')

    # -------------------------------------------------------------- step 3
    pdf.step(3, 'Check your .env file')
    pdf.para(
        'The .env file at the project root holds settings that should not be hard-coded. '
        'One already exists. A minimal working version looks like this:'
    )
    pdf.code([
        'SECRET_KEY=django-insecure-change-me-for-production',
        'DEBUG=True',
        'ALLOWED_HOSTS=localhost,127.0.0.1',
        'SITE_URL=http://localhost:8000',
    ], caption='.env', dark=False)
    pdf.callout(
        'Leave DB_HOST out',
        'As long as there is no DB_HOST line, the project uses SQLite and needs no '
        'database setup at all. That is what you want while developing.',
    )

    # -------------------------------------------------------------- step 4
    pdf.step(4, 'Run the database migrations')
    pdf.para(
        'This is the step that actually builds the database. Migrations are Django\u2019s '
        'record of every table and column the project needs, stored as numbered files '
        'inside each app\u2019s migrations\\ folder. Running them creates db.sqlite3 if it '
        'does not exist and then builds all the tables inside it.'
    )
    pdf.code('python manage.py migrate')
    pdf.para('On a brand-new database you will see each migration applied in turn:')
    pdf.code([
        'Operations to perform:',
        '  Apply all migrations: accounts, admin, announcements, auth,',
        '  complaints, contenttypes, finance, reports, sessions',
        'Running migrations:',
        '  Applying contenttypes.0001_initial... OK',
        '  Applying auth.0001_initial... OK',
        '  Applying accounts.0001_initial... OK',
        '  Applying announcements.0001_initial... OK',
        '  Applying complaints.0001_initial... OK',
        '  Applying finance.0001_initial... OK',
        '  Applying reports.0001_initial... OK',
        '  Applying sessions.0001_initial... OK',
        '                                    ... 30 migrations in total',
    ], caption='Expected output')
    pdf.para(
        'If the database is already up to date you will instead see "No migrations to '
        'apply." That is success too \u2014 it means there was nothing left to do.'
    )
    pdf.para('To see the full list and which ones have been applied:')
    pdf.code('python manage.py showmigrations')
    pdf.small(
        'Applied migrations are marked [X]; pending ones are marked [ ].'
    )
    pdf.callout(
        'You do not need makemigrations',
        'The migration files are already part of the project, so plain migrate is enough '
        'for setup. Only run makemigrations when you have changed a models.py yourself \u2014 '
        'it writes a new migration file describing your change, which you then apply with '
        'migrate. Running it by habit can create migration files nobody asked for.',
        kind='warn',
    )
    pdf.para(
        'Starting over: if you ever want a completely clean database, stop the server, '
        'delete db.sqlite3, and run migrate again. You will get empty tables and will '
        'need to create your admin account once more.'
    )

    # -------------------------------------------------------------- step 5
    pdf.step(5, 'Create your admin login')
    pdf.para(
        'The database is built but has no users yet, and the official pages require a '
        'login. Create an account for yourself:'
    )
    pdf.code('python manage.py createsuperuser')
    pdf.para(
        'It asks for a username, an email address (you may leave it blank) and a '
        'password twice. The password is hidden as you type it, which is normal. If you '
        'choose a short password it will ask you to confirm you want it anyway.'
    )

    # -------------------------------------------------------------- step 6
    pdf.step(6, 'Load the demo data (optional)')
    pdf.para(
        'A brand-new database is completely empty, which makes the pages look broken '
        'when there is simply nothing to show. Two scripts fill it with realistic '
        'sample records. Both are safe to run more than once.'
    )
    pdf.code([
        'python seed_data.py           # users, announcements, records',
        'python seed_finance_data.py   # budget, expenses, projects, reports',
    ])
    pdf.table(
        ['Script', 'What it creates'],
        [
            ['seed_data.py',
             'An admin account (username admin, password admin), announcement '
             'categories, sample ordinances and notices, and public records.'],
            ['seed_finance_data.py',
             'Fiscal year 2026 with budget lines, income and expense entries, '
             'projects and accomplishment reports for both the barangay and SK '
             'funds \u2014 including a few deliberately unpublished records so you can '
             'see what residents do and do not get to see.'],
        ],
        [0.30, 0.70],
        mono_cols=(0,),
    )
    pdf.callout(
        'Change the demo password',
        'seed_data.py creates an admin account with the password "admin". That is fine '
        'on your own machine, but change it before putting this anywhere other people '
        'can reach.',
        kind='warn',
    )

    # -------------------------------------------------------------- step 7
    pdf.step(7, 'Start the server')
    pdf.code('python manage.py runserver')
    pdf.para('Django prints something like this:')
    pdf.code([
        'Watching for file changes with StatReloader',
        'Performing system checks...',
        '',
        'System check identified no issues (0 silenced).',
        'Django version 5.2.14, using settings \'barangay_system.settings\'',
        'Starting development server at http://127.0.0.1:8000/',
        'Quit the server with CTRL-BREAK.',
    ], caption='Expected output')
    pdf.para(
        'Open http://127.0.0.1:8000/ in your browser. Leave this PowerShell window '
        'open \u2014 closing it stops the server. Press Ctrl+C to stop it deliberately. '
        'The server watches your files and restarts itself whenever you save a change, '
        'so you rarely need to restart it by hand.'
    )
    pdf.callout(
        'If the port is already in use',
        'An "Error: That port is already in use" message means something else is on '
        'port 8000 \u2014 usually a server you forgot to stop. Either stop it, or pick '
        'another port:  python manage.py runserver 8080',
    )

    # ------------------------------------------------------------- where to go
    pdf.h2('Where to go once it is running')
    pdf.para(
        'These pages need no login \u2014 they are what residents see:'
    )
    pdf.table(
        ['Page', 'Address'],
        [
            ['Announcements (home)', 'http://127.0.0.1:8000/'],
            ['Submit a complaint', '/complaints/submit/'],
            ['Track a complaint', '/complaints/track/'],
            ['Transparency board', '/announcements/transparency/'],
            ['Budget transparency', '/budget/'],
            ['Barangay budget & expenses', '/budget/barangay/'],
            ['SK budget & expenses', '/budget/sk/'],
            ['Approved projects', '/budget/barangay/projects/'],
        ],
        [0.42, 0.58],
        mono_cols=(1,),
    )
    pdf.para('These require the login you made in step 5:')
    pdf.table(
        ['Page', 'Address'],
        [
            ['Official login', '/accounts/login/'],
            ['Command panel', '/reports/dashboard/'],
            ['Complaints list', '/complaints/official/'],
            ['Complaints map', '/complaints/map/'],
            ['Barangay finances', '/finance/barangay/'],
            ['SK finances', '/finance/sk/'],
            ['Fiscal years', '/finance/years/'],
            ['Django admin', '/admin/'],
        ],
        [0.42, 0.58],
        mono_cols=(1,),
    )

    # ------------------------------------------------------------- reference
    pdf.h2('Everyday commands')
    pdf.table(
        ['What you want', 'Command'],
        [
            ['Activate the environment', '.\\venv\\Scripts\\Activate.ps1'],
            ['Start the server', 'python manage.py runserver'],
            ['Start it on another port', 'python manage.py runserver 8080'],
            ['Stop the server', 'Ctrl+C'],
            ['Apply database changes', 'python manage.py migrate'],
            ['See migration status', 'python manage.py showmigrations'],
            ['Write a migration after editing models', 'python manage.py makemigrations'],
            ['Create an admin user', 'python manage.py createsuperuser'],
            ['Check the project for problems', 'python manage.py check'],
            ['Run the tests', 'python manage.py test'],
            ['Inspect data in Python', 'python manage.py shell'],
        ],
        [0.44, 0.56],
        mono_cols=(1,),
    )

    pdf.small(
        'python manage.py dbshell opens the database in the sqlite3 command-line tool, '
        'but that tool is not installed on this machine, so the command reports '
        '"You appear not to have the \'sqlite3\' program installed". Use '
        'python manage.py shell instead, or open db.sqlite3 in a graphical viewer such '
        'as DB Browser for SQLite.'
    )

    # --------------------------------------------------------- troubleshooting
    pdf.h2('If something goes wrong')
    pdf.table(
        ['Message you see', 'What to do'],
        [
            ['running scripts is disabled on this system',
             'PowerShell is blocking the activate script. Run '
             'Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass, then activate again.'],
            ['No module named django',
             'The virtual environment is not active. Run .\\venv\\Scripts\\Activate.ps1 '
             'and look for the (venv) prefix on your prompt.'],
            ['no such table: complaints_complaint',
             'The migrations have not been run. Run python manage.py migrate.'],
            ['You have N unapplied migration(s)',
             'A warning when the server starts, telling you the database is behind the '
             'code. Stop the server and run python manage.py migrate.'],
            ['That port is already in use',
             'Another server is still running. Stop it, or use '
             'python manage.py runserver 8080.'],
            ['DisallowedHost at /',
             'The address you used is not in ALLOWED_HOSTS in .env. Use '
             'http://127.0.0.1:8000/ or add the hostname to that list.'],
            ['The pages have no styling',
             'Run python manage.py collectstatic, or confirm DEBUG=True in .env while '
             'developing.'],
            ['Everything is empty',
             'The database is built but has no records. Run the two seed scripts from '
             'step 6.'],
        ],
        [0.34, 0.66],
    )

    # -------------------------------------------------------------- appendix
    pdf.h2('Appendix \u2014 switching to Supabase PostgreSQL')
    pdf.para(
        'You do not need this for development; SQLite is the simpler and better choice '
        'while you build. When you deploy somewhere real, PostgreSQL is the right '
        'database, and the project already supports it. Add these keys to .env:'
    )
    pdf.code([
        'DB_HOST=your-project.pooler.supabase.com',
        'DB_PORT=6543',
        'DB_NAME=postgres',
        'DB_USER=postgres',
        'DB_PASSWORD=your-database-password',
    ], caption='.env', dark=False)
    pdf.para(
        'The moment DB_HOST has a value, Django switches to PostgreSQL. Run the '
        'migrations again to build the tables in the new database:'
    )
    pdf.code('python manage.py migrate')
    pdf.callout(
        'The two databases are separate',
        'Switching to PostgreSQL does not carry your SQLite data across \u2014 the new '
        'database starts empty. To move the data, export it first with '
        'python manage.py dumpdata > backup.json, switch the setting, migrate, then '
        'load it with python manage.py loaddata backup.json.',
    )

    pdf.output(OUTPUT)
    return OUTPUT


if __name__ == '__main__':
    path = build()
    size = os.path.getsize(path)
    print('Wrote %s (%.1f KB)' % (path, size / 1024))
