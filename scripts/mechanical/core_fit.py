# SPDX-License-Identifier: MIT
"""Dimensioned placement proposal. Does not edit a saved board."""
import csv


def arrays(data,add,axis,outline):
    # Catalogue maximum body union including keys. Split the mated
    # envelope at 5 mm for display only. Both bodies engage internally.
    for i,(x,d) in enumerate(data["arrays"],1):
        name="ARRAY"+str(i)
        for board,ref,part,y,z,face,col in [
            ("MAIN",300+i,"SEAF-50-05.0-L-06-2-A-K-TR",27.45,32.45,"+Y","#263747"),
            ("CORE",400+i,"SEAM-50-03.0-L-06-2-A-K-TR",32.45,35.45,"-Y","#445f72")]:
            axis(board,name,part,(x,d,y if board=="MAIN" else z),face,
                 f"J{ref}. 6 × 50, 1.27 mm pitch. 8 mm mated height. Verify A1 and alignment.","array centre")
            # SEAM key projects 0.89 beyond the 68.48 mm header body.
            left,right=(34.66,34.66) if board=="MAIN" else (34.24,35.13)
            add(board,name,outline((x-left,x+right,d-4.80,d+4.80,y,z)),col,"part")


