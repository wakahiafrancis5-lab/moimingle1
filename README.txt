MOIMINGLE
Stage 1: run setup.bat ONCE (needs Python 3.12 + internet). After that, use start.bat.
Later stages: extract the new zip over this folder (choose "replace"), then run start.bat.
Admin: register with admission number CPE/3671/25, set your password, then open /admin/.
Sample admission numbers: data/sample_admissions.csv (20 test students).
To import real ones: python manage.py import_admissions yourfile.csv   (columns: admission_number,full_name,course)
 (a point-and-click upload page comes in Stage 7)
