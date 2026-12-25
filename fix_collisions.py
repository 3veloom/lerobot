"""Βοηθάει το Gazebo να μπορεί να υπολογίζει σωστά και αξιόπιστα την επαφή της δαγκάνας του SO-ARM101 με τα αντικείμενα που προσπαθεί να πιάσει."""
import re
import shutil
import sys
from pathlib import Path

ws = Path.home() / 'ros2_ws'
found = list((ws / 'src').rglob('so101_macros.xacro'))
if len(found) != 1:
    sys.exit(f'Περίμενα ένα so101_macros.xacro, βρήκα: {found}')
macros = found[0] #παίρνουμε το ένα αρχείο που θέλουμε 
follower = macros.parent / 'end_effectors' / 'so101_ee_follower.xacro' 


def box(xyz, size): #παιρνει σαν παραμετρους τη θέση και τις διαστάσεις του κουτιού
    return (f'  <collision>\n        <origin xyz="{xyz}" rpy="0 0 0"/>\n'
            f'        <geometry><box size="{size}"/></geometry>\n      </collision>\n    ')
#colision είναι το στοιχείο που δηλώνει στο URDF ότι αυτό το σχήμα θα χρησιμοποιηθεί για υπολογισμούς σύγκρουσης.
#origin καθορίζει τη θέση και τον προσανατολισμό του collision box σε σχέση με το link στο οποίο ανήκει.

#αυτή η συνάρτηση είναι απαραίτητη για την τροποποίηση των αρχείων διατηρώντας ένα αντίγραφο ασφαλείας
def edit(path, change):
    backup = Path(f'{path}.bak') #δημιουργία του buck up
    if not backup.exists():
        shutil.copy(path, backup)
    path.write_text(change(backup.read_text()))  # τροποποίηση του αρχείου
    print('OK', path)


# 1. Βγάζει τη σύγκρουση mesh από όλα τα μέρη
edit(macros, lambda s: re.sub(r'\s*<collision>.*?</collision>', '', s, flags=re.S))


# 2. Βάζει ένα κουτί σε κάθε δαγκάνα
def add_boxes(s):
    for link, col in (
            ('gripper_link', box('-0.013 0 -0.0895', '0.006 0.012 0.029')),
            ('moving_jaw_so101_v1_link', box('-0.0072 -0.0661 0.0188', '0.006 0.029 0.012'))):
        start = s.index(f'<link name="{link}">')
        end = s.index('</link>', start)
        s = s[:end] + col + s[end:]
    return s


edit(follower, add_boxes)

# 3. Πιο απαλό κλείσιμο της δαγκάνας
pick = ws / 'so101_pick.py'
if pick.exists():
    pick.write_text(pick.read_text().replace('OPEN, CLOSED = 0.8, -0.1', 'OPEN, CLOSED = 0.8, -0.03'))
    print('OK', pick)
