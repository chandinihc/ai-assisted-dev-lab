# Survey statistics

Run all eight analyses with Python 3:

```powershell
python .\csv-parser\survey_statistics.py
```

By default the program reads `Class survey.csv` next to the script. Supply a
different CSV path as an argument to analyze another export. Each analysis is
also available as a function taking an optional CSV path. Multi-select music
answers accept commas and semicolons; each app is counted once per student.
For tied counts, answers are ordered alphabetically. Sleep rows without a section
or a valid number from 0 to 24 are reported as dropped. AI percentages use only
Yes, Sometimes, and No answers.

Run the tests from the repository root with:

```powershell
python -m unittest discover -s .\csv-parser -p "test_*.py"
```
