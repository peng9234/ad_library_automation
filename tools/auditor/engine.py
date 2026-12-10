"""Independent R1-R6 audit of a Spec, saved libraries, archived STEP, and backup."""

from functools import cached_property
from hashlib import file_digest
from pathlib import Path

from tools.config import WORKSPACE_ROOT, load_audit_rules, load_design_standards
from tools.spec import load_spec
from tools.spec.geometry import resolve_footprint, resolve_symbol

from .component_rules import SPEC_AND_SYMBOL_CHECKS, read_datasheet
from .model_rules import MODEL_AND_XREF_CHECKS, measure_archive, measure_embed
from .pcb_geometry import copper_clearance
from .pcb_rules import PCB_CHECKS
from .pcblib_parser import parse_pcblib
from .regression import REGRESSION_CHECKS, baseline_files, baseline_pair
from .report import RULE_IDS, AuditReport, RuleResult, write_report
from .schlib_parser import parse_schlib

CHECKS = SPEC_AND_SYMBOL_CHECKS | PCB_CHECKS | MODEL_AND_XREF_CHECKS | REGRESSION_CHECKS


def _capture(action):
    try:
        return action()
    except Exception as error:
        return error


def _value(value):
    if isinstance(value, Exception):
        raise ValueError(f"{type(value).__name__}: {value}") from value
    return value


class AuditInputs:
    def __init__(self, spec_path, standards, schematic, pcb, backup_dir, archive, report, *,
                 allowed_changed_symbols: set[str] | None = None, allowed_changed_footprints: set[str] | None = None,
                 allowed_removed_symbols: set[str] | None = None,
                 parsed_schlib=None, parsed_pcblib=None, parsed_baseline_pair=None):
        self.spec_path, self.standards, self.report = spec_path, standards, report
        self.schematic_path, self.pcb_path, self.backup_dir = schematic, pcb, backup_dir
        self._archive = archive
        self._memo = {}
        self.allowed_changed_symbols = allowed_changed_symbols
        self.allowed_changed_footprints = allowed_changed_footprints
        self.allowed_removed_symbols = allowed_removed_symbols
        self.parsed_baseline_pair = parsed_baseline_pair
        if parsed_schlib is not None:
            self._memo["schlib"] = parsed_schlib
        if parsed_pcblib is not None:
            self._memo["pcblib"] = parsed_pcblib

    @property
    def declared_symbols(self):
        if self.allowed_changed_symbols is None:
            return {self.spec.symbol.name}
        return self.allowed_changed_symbols

    @property
    def declared_footprints(self):
        if self.allowed_changed_footprints is None:
            return {self.spec.package.footprint_name}
        return self.allowed_changed_footprints

    @property
    def removed_symbols(self):
        return set(self.allowed_removed_symbols or ())

    def _load(self, name, action):
        if name not in self._memo:
            self._memo[name] = _capture(action)
        return _value(self._memo[name])

    @property
    def spec(self):
        return self._load("spec", lambda: load_spec(self.spec_path, standards=self.standards))

    @property
    def datasheet(self):
        return self._load("datasheet", lambda: read_datasheet(self.spec_path, self.spec))

    @property
    def expected_symbol(self):
        return self._load("expected symbol", lambda: resolve_symbol(self.spec, self.standards))

    @property
    def expected_fp(self):
        return self._load("expected footprint", lambda: resolve_footprint(self.spec, self.standards))

    @property
    def sch_lib(self):
        return self._load("schlib", lambda: parse_schlib(self.schematic_path))

    @property
    def pcb_lib(self):
        return self._load("pcblib", lambda: parse_pcblib(self.pcb_path))

    @property
    def symbol(self):
        return self.sch_lib["symbols"][self.spec.symbol.name]

    @property
    def footprint(self):
        return self.pcb_lib["footprints"][self.spec.package.footprint_name]

    @property
    def copper(self):
        return self._load("copper", lambda: copper_clearance(self.footprint))

    @property
    def archive_path(self):
        return self._archive or WORKSPACE_ROOT / self.standards.library_files.models_3d / self.spec.package.model3d.filename

    @property
    def pcb_filename(self):
        return Path(self.standards.library_files.pcb).name

    @property
    def pcb_aliases(self):
        configured = self.standards.library_files.pcb
        return configured, WORKSPACE_ROOT / configured, self.pcb_path

    @cached_property
    def expected_placement(self):
        model = self.spec.package.model3d
        return (model.rotation_deg, model.offset_mm) if model.generator == "external_step" else ((0,)*3, (0,)*3)

    @property
    def archive_bytes(self):
        return self._load("STEP bytes", self.archive_path.read_bytes)

    @property
    def archive_metrics(self):
        return self._load("archive STEP measurements", lambda: measure_archive(self))

    @property
    def embedded_metrics(self):
        return self._load("embedded STEP measurements", lambda: measure_embed(self))

    @property
    def measurements(self):
        archive = _capture(lambda: self.archive_metrics)
        embedded = _capture(lambda: self.embedded_metrics)
        return _value(archive), _value(embedded)

    @property
    def baseline_files(self):
        return self._load("backup files", lambda: baseline_files(self))

    @property
    def baseline_pair(self):
        return self._load("baseline pair", lambda: baseline_pair(self))


def _file_hash(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def _input_evidence(ctx):
    inputs = {"spec": ctx.spec_path, "schlib": ctx.schematic_path, "pcblib": ctx.pcb_path}
    try:
        inputs["step"] = ctx.archive_path
        inputs["datasheet"] = ctx.datasheet[0]
    except ValueError:
        pass
    result = {}
    for name, path in inputs.items():
        digest = _capture(lambda: _file_hash(path))
        result[name] = {"path": str(path), **({"error": str(digest)} if isinstance(digest, Exception)
                                             else {"sha256": digest})}
    return result


def _waivers(ctx, definitions):
    result = {}
    spec = _capture(lambda: ctx.spec)
    if isinstance(spec, Exception):
        return result
    ctx.report.part_id, ctx.report.category = spec.part_id, spec.category
    for waiver in spec.audit_waivers:
        rule_id = waiver.rule_id
        rule = definitions.get(rule_id)
        if not rule or rule.severity != "WARNING":
            severity = rule.severity if rule else "unknown"
            ctx.report.errors.append(f"waiver rejected for {rule_id} ({severity}); only WARNING rules can be waived")
        elif rule_id in result:
            ctx.report.errors.append(f"duplicate waiver for {rule_id}")
        else:
            result[rule_id] = waiver.model_dump()
    return result


def audit_component(spec_path, *, schlib=None, pcblib=None, backup_dir=None, output_dir=None,
                    standards=None, archive_step=None,
                    allowed_changed_symbols: set[str] | None = None, allowed_changed_footprints: set[str] | None = None,
                    allowed_removed_symbols: set[str] | None = None,
                    parsed_schlib=None, parsed_pcblib=None, parsed_baseline_pair=None):
    """Run every audit rule. Supplied parses must represent the exact files being audited."""
    spec_path = Path(spec_path).resolve()
    output = Path(output_dir).resolve() if output_dir else spec_path.parent / "audit"
    report = AuditReport(spec_path, output, 1)
    output.mkdir(parents=True, exist_ok=True)
    # Do not leave an earlier run's proof attached to a failed rerun.
    for name in ("overlay.png", "embedded.step", "archive.inspection.json", "embedded.inspection.json"):
        (output / name).unlink(missing_ok=True)
    config = _capture(lambda: standards or load_design_standards())
    loaded = _capture(lambda: load_audit_rules(standards=_value(config)))
    definitions = {rule.id: rule for rule in loaded.rules} if not isinstance(loaded, Exception) else {}
    if isinstance(loaded, Exception):
        report.errors.append(f"cannot load audit rules: {loaded}")
    else:
        report.ruleset_version = loaded.schema_version
    if extra := (definitions.keys() | CHECKS.keys()) - set(RULE_IDS):
        report.errors.append(f"unexpected rule IDs: {sorted(extra)}")
    ctx = None
    waivers = {}
    if not isinstance(config, Exception):
        ctx = AuditInputs(
            spec_path, config, Path(schlib).resolve() if schlib else WORKSPACE_ROOT / config.library_files.schematic,
            Path(pcblib).resolve() if pcblib else WORKSPACE_ROOT / config.library_files.pcb,
            Path(backup_dir).resolve() if backup_dir else None,
            Path(archive_step).resolve() if archive_step else None, report,
            allowed_changed_symbols=allowed_changed_symbols, allowed_changed_footprints=allowed_changed_footprints,
            allowed_removed_symbols=allowed_removed_symbols,
            parsed_schlib=parsed_schlib, parsed_pcblib=parsed_pcblib, parsed_baseline_pair=parsed_baseline_pair,
        )
        waivers = _waivers(ctx, definitions)
        report.evidence["inputs"] = _input_evidence(ctx)
    for rule_id in RULE_IDS:
        rule = definitions.get(rule_id)
        checker = CHECKS.get(rule_id)
        severity = rule.severity if rule else "BLOCKER"
        waiver = None
        try:
            if rule is None or checker is None or ctx is None:
                raise ValueError("missing rule definition, implementation or configuration")
            outcome = checker(ctx)
            status, detail = outcome.status, outcome.detail
            if status not in {"PASS", "FAIL", "NA"}:
                raise ValueError(f"invalid rule result: {status}")
            if status == "FAIL" and severity == "WARNING" and rule_id in waivers:
                status, waiver = "WAIVED", waivers[rule_id]
        except Exception as error:
            severity, status, detail = "BLOCKER", "FAIL", f"{type(error).__name__}: {error}"
        report.rules.append(RuleResult(rule_id, rule.title if rule else rule_id, severity, status, detail,
                                       rule.remediation if rule else "", rule.threshold_ref if rule else None, waiver))
    if ctx and _input_evidence(ctx) != report.evidence["inputs"]:
        report.errors.append("audit input changed during inspection")
    write_report(report)
    return report


def make_r6_verifier(spec_path, *, output_dir=None, archive_step=None, on_pass=None, require_warning_waivers=False):
    """Adapt the runner's verifier callback to a full independent audit of the saved pair."""
    def verify(spec, paths, backup, standards):
        report = audit_component(spec_path, schlib=paths["schematic"], pcblib=paths["pcb"],
                                 backup_dir=backup.batch_dir, output_dir=output_dir, standards=standards,
                                 archive_step=archive_step)
        if not report.passed or report.blocker_count or (require_warning_waivers and report.warning_count):
            return False
        if on_pass is not None:
            on_pass(spec, report, standards)
        return True

    return verify
