# Import rule: nothing in this package may import from web, lobby or match.
#
# Physics is pure maths: ball, paddle and bounce calculations with no
# knowledge of sockets or players. Keeping it that way means it can be
# tested on its own and can never cause a circular import.
