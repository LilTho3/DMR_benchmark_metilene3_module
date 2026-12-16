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

from postprocess_metilene3 import postprocess_metilene3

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
            # The data filter also strips leading slashes from archived paths.
            archive.extractall(path=input_dir, filter="data")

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
        #Because args$output currently looks like yamloutputid_actualpath 

        output_key = "methods.called_DMRs="
        outputs = []
        for omni_output in args.output: 
        	if omni_output.startswith(output_key): 
        		outputs.append(omni_output[len(output_key):]) 
        		#So if outputkey has 3 characters, file name format is ABC=truepath
        		#and we take from 4 onwards : 'ABC_truepath'[3:] is 'truepath'  
        if len(outputs) != 1 or not outputs[0]:
                parser.error("Expected exactly one --output methods.called_DMRs=<path>")
        output_file_path = Path(outputs[0])
        output_dir = output_file_path.parent
        output_dir.mkdir(parents=True, exist_ok=True)

        # GROUP NAMES: strip trailing digits

        with data_file.open(encoding="utf-8") as handle:
            header = handle.readline().rstrip("\r\n").split("\t")
        samples = header[2:]
        groups = list(re.sub(r"[0-9]+$", "", sample) for sample in samples) 
        #strips the numbers at the end of the sample names to keep just the group 
        metadata_file = Path(output_dir, "groups.tsv")
        df = pd.DataFrame({"ID": samples,"Group": groups})
        df.to_csv(metadata_file, sep="\t", index=False)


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
