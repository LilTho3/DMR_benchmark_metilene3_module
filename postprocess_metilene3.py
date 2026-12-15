import pandas as pd
from pathlib import Path


def postprocess_metilene3(input_file, output_file):

    # Read the TSV file
    df = pd.read_csv(input_file, sep="\t")

    # Select and reorder the columns
    df = df[["chr", "start", "stop", "meandiffabs", "p-kwt", "length"]]
    
    df = df.rename(columns={
    "meandiffabs": "delta_M",
    "p-kwt": "p_value", 
    "length": "nb_CpGs"
})

    # Save as a BED file
    df.to_csv(
        output_file,
        sep="\t",
        index=False,
        header=True
    )