library(argparse) 
options(warn = 1)
parser <- ArgumentParser(description = "Benchmarking entrypoint")

parser$add_argument("--output_dir", "-o", dest = "output_dir", type = "character",
  help = "output directory where files will be saved", default = getwd(), required = TRUE)
  
parser$add_argument("--name", "-n", dest = "name", type = "character",
  help = "name of the module", required = TRUE)
  
parser$add_argument("--data", "-d", dest = "data", type = "character",
  help = "input data file", required = TRUE)

parser$add_argument("--output", action = "append", default = character(0),
	help = "key=path, repeatable (e.g. data.neurons=/path/file)")


# get arguments
args <- parser$parse_args()

#INPUT FILE
input_dir <- tempfile(pattern = "dataset_") #create temporary extraction directory
dir.create(input_dir)

untar(tarfile = args$data,exdir = input_dir, tar = "internal") #input data is .tar.gz !!
print(list.files(input_dir, recursive = TRUE, full.names = TRUE, include.dirs = TRUE)) #for debugging 

#Recursively look for the 'metilene' directory inside the archive (avoid issues with unzipping that includes a big 'neurons' directory at the root) 

# Find all extracted directories
dirs <- list.dirs(path = input_dir, recursive = TRUE, full.names = TRUE)

# Select the metilene directory
metilene_dir <- dirs[basename(dirs) == "metilene"]
if (length(metilene_dir) != 1) {stop("Expected exactly one metilene directory, found ",length(metilene_dir))}

# Retrieve files inside the directory
files <- list.files(path = metilene_dir, full.names = TRUE)
files <- files[basename(files) == "metilene.tsv"]

if (length(files) != 1) {
    stop("Expected exactly one metilene.tsv file in the metilene directory, found ",length(files))}

data_file <- files[1]


#GROUP NAMES
header <- strsplit(readLines(data_file, n = 1), "\t")[[1]]
samples <- header[-c(1, 2)]
groups <- unique(sub("[0-9]+$", "", samples))

group1_name <- groups[1]
group2_name <- groups[2]

#OUTPUT PATH
#Because args$output currentlt looks like yamloutputid_actualpath 
output_file_path <- sub("^methods\\.called_DMRs=","",unlist(args$output))
output_dir <- dirname(output_file_path) #we overwrite the above --outputdir just to make sure we store things in the same location 

#Run metilene 
bed_file <- file.path(output_dir, "metilene_DMRs.bed")
system2(
    command = "./metilene_v0.2-9/metilene",
    args = c("-a", group1_name, "-b", group2_name, data_file),
    stdout = bed_file
)

#Zip outputs to format expected by the master yaml 

#MAY NEED EXTRA POSTPROCESSING TO GET TO ONE FORMAT REGARDLESS OF METHOD 

system2(
    command = "gzip",
    args = c("-c", shQuote(bed_file)),
    stdout = output_file_path
)

unlink(bed_file)
unlink(input_dir, recursive = TRUE)