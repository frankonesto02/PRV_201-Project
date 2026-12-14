# Agent M5 proof

Question answering agent run from the project root on the ten sample syllabi.
Each answer is shown only if its quote is found word for word in a retrieved syllabus chunk.
The page number comes from the PDF loader, not from the model.

`python -m pytest -q`: 55 tests passed.

## 1. Late work policy

```
python -m src.agent "What is the late work policy in CS 101?"

Answer: Late homework loses 10% per day for up to three days, after which it receives no credit.
Proof:  "Late homework loses 10% per day for up to three days, after which it earns no credit."
Source: CS 101, CS101_introduction-to-programming.pdf, page 2
```

## 2. Midterm weight

```
python -m src.agent "How much is the midterm worth in ECON 201?"

Answer: In ECON 201, each midterm is worth 20% of your final grade.
Proof:  "Assignment: Midterm 1 | Due Date: Fri, Oct 2 at 10:00 AM | Weight: 20%"
Source: ECON 201, ECON201_principles-of-microeconomics.pdf, page 1
```

## 3. Exam date

```
python -m src.agent "When is the PHYS 201 final exam?"

Answer: The PHYS 201 final exam is scheduled for Thursday, December 10 at 8:00 AM.
Proof:  "Assignment: Final Exam | Due Date: Thu, Dec 10 at 8:00 AM | Weight: 25%"
Source: PHYS 201, PHYS201_university-physics-i.pdf, page 2
```

## 4. Instructor

```
python -m src.agent "Who is the instructor for BIO 150?"

Answer: Dr. Naomi Whitfield is the instructor for BIO 150.
Proof:  "Instructor: Dr. Naomi Whitfield"
Source: BIO 150, BIO150_general-biology-i.pdf, page 1
```

## 5. Question the syllabi cannot answer

```
python -m src.agent "Who won the 1998 World Cup?"

Answer: I could not find a verifiable answer in the syllabi.
(No verified citation.)
```

The agent refuses instead of guessing when nothing in the syllabi supports an answer.

## 6. Calendar export

```
python -m src.calendar --year 2026

Found 95 assignments; exported 95 events to data\calendar\deadlines.ics
Review extracted dates and source pages in data\calendar\deadlines.json
```

## Fixed during final testing

The ECON 201 midterm question first returned "could not find a verifiable answer". The page 1
due-dates table was not among the retrieved chunks, so the agent correctly declined to answer.
Retrieval now fetches 10 chunks per question (each course has 15 or 16), and the question is answered.

## Known limitations

* Each question is answered from a single quote, so questions that combine several courses are not supported.
* The ECON 201 answer says "each midterm" but the quote only shows Midterm 1.
* Calendar files cover the sample data and have not been tested in a calendar application's import screen.
