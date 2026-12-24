"""ArduMorph on Mars: gravity 3.71 m/s2 and air of 0.020 kg/m3 (Earth has 1.225). Import this before anything else from ardumorph."""
import ardumorph.physics as P
P.G, P.RHO = 3.71, 0.020
import ardumorph.aero as A
A.G, A.RHO = P.G, P.RHO
