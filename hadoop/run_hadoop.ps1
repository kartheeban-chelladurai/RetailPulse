# Uploads retail_sales.csv to HDFS, runs the Streaming job and downloads results.txt.
# HDFS must already be running. This script does not start, format or configure Hadoop.
$ErrorActionPreference = "Stop"

# Absolute script paths replace "-files mapper.py,reducer.py", which fails on Windows.
# This works because the local runner executes both tasks on this machine.
$here = $PSScriptRoot -replace '\\', '/'
if ($here -match '\s') { throw "Hadoop Streaming splits commands at spaces. Move the project to a path without spaces: $here" }
$csv = "$here/retail_sales.csv"
if (-not (Test-Path $csv)) { throw "retail_sales.csv not found. Run generate_dataset.py in the hadoop folder first." }

$root = $env:HADOOP_HOME
if (-not $root) { $root = "C:\hadoop" }
$jar = Get-ChildItem (Join-Path $root "share\hadoop\tools\lib") -Filter "hadoop-streaming-*.jar" | Select-Object -First 1
if (-not $jar) { throw "Hadoop Streaming JAR not found under $root." }

$fs = (hdfs getconf -confKey fs.defaultFS | Select-Object -Last 1).Trim()
$output = "/retail/output-$(Get-Date -Format 'yyyyMMdd-HHmmss-fff')"

# "hadoop fs", not "hdfs dfs": on Windows hdfs.cmd returns 0 even when it fails.
hadoop fs -mkdir -p /retail/input
if ($LASTEXITCODE -ne 0) { throw "Cannot reach HDFS. Start it with start-dfs.cmd, wait for it to leave safe mode, then retry." }
hadoop fs -put -f $csv /retail/input/
if ($LASTEXITCODE -ne 0) { throw "Upload to HDFS failed." }

$jobArgs = @(
    "jar", $jar.FullName,
    "-D", "mapreduce.framework.name=local",
    "-D", "fs.defaultFS=$fs",
    "-D", "mapreduce.job.reduces=1",
    "-input", "/retail/input/retail_sales.csv",
    "-output", $output,
    "-mapper", "python $here/mapper.py",
    "-reducer", "python $here/reducer.py"
)
hadoop @jobArgs
if ($LASTEXITCODE -ne 0) { throw "MapReduce failed." }

hadoop fs -test -e "$output/_SUCCESS"
if ($LASTEXITCODE -ne 0) { throw "Missing _SUCCESS in $output." }
hadoop fs -get -f "$output/part-00000" "$here/results.txt"
if ($LASTEXITCODE -ne 0) { throw "Download of results failed." }
Get-Content "$here/results.txt" | Select-String "^TOTAL\|"
