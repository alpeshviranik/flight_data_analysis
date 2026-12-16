import argparse
import json
import os
from flight_pipeline.generator import generate_flight_files
from flight_pipeline.analyzer import analyze_flight_files

def main():
    parser = argparse.ArgumentParser(description="Flight data generation and analysis")
    sub = parser.add_subparsers(dest="command")

    def add_generation_args(command):
        command.add_argument("--files", type=int, default=5000)
        command.add_argument("--min-records", type=int, default=50)
        command.add_argument("--max-records", type=int, default=100)
        command.add_argument("--min-cities", type=int, default=100)
        command.add_argument("--max-cities", type=int, default=200)
        command.add_argument("--dirty-min", type=float, default=0.005)
        command.add_argument("--dirty-max", type=float, default=0.01)
        command.add_argument("--seed", type=int, default=None)

    gen = sub.add_parser("generate", help="Generate JSON flight data")
    add_generation_args(gen)
    gen.add_argument("--output-dir", default="/tmp/flights")

    analyze = sub.add_parser("analyze", help="Analyze existing JSON files")
    analyze.add_argument("--input-dir", default="/tmp/flights")
    analyze.add_argument("--output-dir", default="output")
    analyze.add_argument("--top-n", type=int, default=25)

    run = sub.add_parser("run", help="Generate data and analyze it")
    add_generation_args(run)
    run.add_argument("--input-dir", default="/tmp/flights")
    run.add_argument("--output-dir", default="output")
    run.add_argument("--top-n", type=int, default=25)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    if args.command == "generate":
        result = generate_flight_files(args.output_dir, args.files, args.min_records,
            args.max_records, args.min_cities, args.max_cities,
            args.dirty_min, args.dirty_max, args.seed)
        print("DATA GENERATION RESULT")
        print(json.dumps(result, indent=2))
        return

    if args.command == "run":
        result = generate_flight_files(args.input_dir, args.files, args.min_records,
            args.max_records, args.min_cities, args.max_cities,
            args.dirty_min, args.dirty_max, args.seed)
        print("DATA GENERATION RESULT")
        print(json.dumps(result, indent=2))

    summary = analyze_flight_files(args.input_dir, args.output_dir, args.top_n)
    print("\nDATA ANALYSIS RESULT")
    print(json.dumps(summary, indent=2))
    print("\nReports saved to: {}".format(os.path.abspath(args.output_dir)))

if __name__ == "__main__":
    main()
