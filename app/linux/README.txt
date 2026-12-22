PRIMESEARCH FOR LINUX

A small poet, trained on Walt Whitman, is hidden at the front of a very large number.
This program searches for a version of that number that is prime.

Needs a 64-bit Intel or AMD processor and Python 3. Nothing to install.

FIRST TIME     ./start.sh --check     repeats one test from the first PC and compares the answers
TO START       ./start.sh
TO STOP        Ctrl+C. It carries on from where it was next time.
TO WATCH IT    ./watch.sh             in a second terminal, while the search runs

It uses all but one of the processor's cores at the lowest priority. Laptops get hot, so keep it
plugged in, on a hard surface, with the lid open. For a cooler, quieter laptop use fewer cores:

               ./start.sh -n 2

It doesn't use the internet. If it finds a prime it writes search/FOUND.txt. Copy that file to
the PC that will do the full proof, and stop the search on the other PCs.

SEVERAL PCS
Each PC checks the candidates in its own random order, so they rarely repeat each other's work.
Give each one a fresh copy of the package, not a copy of a folder that has already been running.
Each PC's live view shows only its own tests.
