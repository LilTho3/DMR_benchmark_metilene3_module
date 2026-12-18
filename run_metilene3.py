#!/usr/bin/env python3
"""OmniBenchmark entrypoint for metilene (Python 3.12+)."""

import argparse
import re
import sys
import subprocess
import tarfile
import tempfile
from pathlib import Path
import pandas as pd


def postprocess_metilene3(input_file, output_file):
    # Read the TSV file
    df = pd.read_csv(input_file, sep="\t")

    # metilene3 change output:
        # length -> numC
        # meandiff -> delta
        # p-kwt -> p_value
        # mean => parse "{meang1}|{meang2}" to get mean_Meth1 and mean_Meth2
    
    df = df.rename(columns={
        "length": "numC",
        "p-kwt": "p_value", 
        "meandiff": "delta",
        "stop": "end"
    })

    # Parse the mean column
    df[["mean_Meth1", "mean_Meth2"]] = df["mean"].str.split("|", expand=True)
    df["mean_Meth1"] = df["mean_Meth1"].astype(float)
    df["mean_Meth2"] = df["mean_Meth2"].astype(float)

    # order output cols: chr, start, end, numC, mean_Meth1, mean_Meth2, delta, p_value
    df = df[["chr", "start", "end", "numC", "mean_Meth1", "mean_Meth2", "delta", "p_value"]]

    # Save as a BED file
    df.to_csv(
        output_file,
        sep="\t",
        index=False,
        header=True
    )

def main():
    parser = argparse.ArgumentParser(description="Benchmarking entrypoint")
    parser.add_argument("--output_dir", "-o", required=True, default=str(Path.cwd()),
                        help="output directory where files will be saved")
    parser.add_argument("--name", "-n", required=True, help="name of the module")
    parser.add_argument("--data", "-d", required=True, help="input data file")
    parser.add_argument("--output", action="append", default=[],
                        help="key=path, repeatable (e.g. data.neurons=/path/file)")
    args = parser.parse_args()

    # INPUT FILE: extract the .tar.gz into a temporary directory.
    with tempfile.TemporaryDirectory(prefix="dataset_") as tmp:
        input_dir = Path(tmp)
        with tarfile.open(args.data, mode="r:gz") as archive:
            archive.extractall(path=input_dir)

        print([str(p) for p in sorted(input_dir.rglob("*"))], flush=True)

        # Recursively find exactly one directory named metilene.
        dirs = [p for p in input_dir.rglob("metilene") if p.is_dir()]
        if len(dirs) != 1:
            raise ValueError(f"Expected exactly one metilene directory, found {len(dirs)}")
        metilene_dir = dirs[0]
        files = [p for p in metilene_dir.iterdir() if p.name == "metilene.tsv" and p.is_file()]
        if len(files) != 1:
            raise ValueError(f"Expected exactly one metilene.tsv file in the metilene directory, found {len(files)}")
        data_file = files[0]

        # OUTPUT PATH: use the path supplied by OmniBenchmark.
        # Because args$output currently looks like yamloutputid_actualpath 

        output_key = "methods.called_DMRs="
        outputs = []
        for omni_output in args.output:
            if omni_output.startswith(output_key):
                outputs.append(omni_output[len(output_key):])
                # So if outputkey has 3 characters, file name format is ABC=truepath
                # and we take from 4 onwards: 'ABC_truepath'[3:] is 'truepath'
        
        if len(outputs) != 1 or not outputs[0]:
            parser.error("Expected exactly one --output methods.called_DMRs=<path>")

        output_file_path = Path(outputs[0])
        output_dir = output_file_path.with_suffix('')  # Remove the file extension to get the directory
        output_dir.mkdir(parents=True, exist_ok=True)

        # GROUP NAMES: strip trailing digits

        with data_file.open(encoding="utf-8") as handle:
            header = handle.readline().rstrip("\r\n").split("\t")
        samples = header[2:]
        print(f"Samples: {samples}")

        # strip all numbers from sample names to keep just the group 
        groups = [re.sub(r"[0-9]+", "", sample) for sample in samples] 
        groups = [group.split(".")[0] if "." in group else group for group in groups]  # Remove any trailing .x, .y etc
        print(f"Groups: {groups}")

        metadata_file = Path(output_dir, "groups.tsv")
        df = pd.DataFrame({"ID": samples,"Group": groups})
        df.to_csv(metadata_file, sep="\t", index=False)


        # INSTALL METILENE: run the install_metilene.sh script to compile metilene3.py
        install_script_path = Path(__file__).resolve().parent / "install_metilene.sh"
        subprocess.run(["bash", str(install_script_path)], check=True, cwd=Path(__file__).resolve().parent)

        #RUN METILENE
        #Script path defined relatived to the directory where the current script (__file__) is ran from.
        
        script_path = (Path(__file__).resolve().parent/ "metilene3_code"/ "metilene3.py")
        subprocess.run([sys.executable, str(script_path),
                "-g", metadata_file,
                 "-i", str(data_file),
                 "-o", output_dir],
                 check=True)
        
        #CALL SOMETHING TO POSTPROCESS THE METILENE OUTPUT DMRs.tsv AND SAVE IT UNDER THE RIGHT NAME
        postprocess_metilene3(
            input_file= output_dir/"DMRs.tsv",
            output_file=output_file_path
        )

if __name__ == "__main__":
    main()
