"""Links into the LET reviewer (let-reviewer/), shared by the exam, kalendaryo, gabay and story pages."""

LET = "/let-reviewer/"
LINKS = [("Aling exam ang para sa degree mo?", "which-let-exam-to-take/"),
         ("Requirements at filing", "let-requirements-and-application/"),
         ("Schedule at passing score", "let-schedule-and-passing-score/"),
         ("General Education", "general-education/"),
         ("Professional Education", "professional-education/"),
         ("Specialization", "specializations/"),
         ("Mock exams", "let-mock-exams/"),
         ("Flashcards", "let-flashcards/"),
         ("Study planner na may calendar reminders", "let-study-planner/"),
         ("Pre-test at post-review test", "let-pre-test-and-post-test/")]


def let_box(title="📘 Magte-take ng LET sa 2027?", full=False):
    """The reviewer box. full=True adds a link to each main part of the reviewer."""
    more = ("<ul>" + "".join(f'<li><a href="{LET}{path}">{label}</a></li>' for label, path in LINKS) + "</ul>") if full else ""
    return (f'<section class="box"><h2>{title}</h2><p>Libreng LET reviewer: lessons, mahigit 3,000 practice questions na may paliwanag, '
            f'at 19 mock exams na may timer. Walang sign-up. <a href="{LET}">Simulan ang review →</a></p>{more}</section>')
