import sys
from pathlib import Path
import setup_build as b
d=Path(sys.argv[1])
b.SETUP=d
for mode in [True,False]:
 b.compilar(d/'pkg',d/('test'+str(mode)+'.exe'),mode)
