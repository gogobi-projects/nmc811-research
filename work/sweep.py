# Change to True after you have checked the pilot and the mesh test.
RUN_MATRIX = False
if RUN_MATRIX:
    with open("matrix.csv","w",newline="") as f:
        out = csv.writer(f)
        out.writerow(["rate_C","initial_soc","D_factor","A_minus_B_60s_mV",
                      "A_minus_B_600s_mV","A_minus_B_1800s_mV","peak_abs_gap_mV","status"])
        for rate in (0.5,1,1.5):
            for soc in (0.4,0.6,0.8):
                for factor in (1.0,0.5,2.0):
                    try:
                        result = compare(rate,soc,mesh=(15,18,36),d_factor=factor)
                        gap = result[-1]
                        out.writerow([rate,soc,factor,*gap[[59,599,1799]],max(abs(gap)),"ok"])
                        export(result,f"rest_{rate}C_{soc}SOC_{factor}D")
                    except (RuntimeError,pybamm.SolverError) as err:
                        out.writerow([rate,soc,factor,None,None,None,None,str(err)])
                    f.flush()
