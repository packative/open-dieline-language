"""A small validator for the subset of JSON Schema that the resolved-dieline schema uses."""
import re


def validate(value, schema, root=None, path="$"):
    """Return a list of error strings; empty when the value matches."""
    root = root or schema
    errs = []
    if "$ref" in schema:
        target = root
        for part in schema["$ref"].lstrip("#/").split("/"):
            target = target[part]
        return validate(value, target, root, path)
    if "oneOf" in schema:
        hits = [s for s in schema["oneOf"] if not validate(value, s, root, path)]
        if len(hits) != 1:
            errs.append(f"{path}: matches {len(hits)} of oneOf")
    t = schema.get("type")
    if t is not None:
        names = t if isinstance(t, list) else [t]
        ok = False
        for n in names:
            ok = ok or {
                "object": isinstance(value, dict), "array": isinstance(value, list), "string": isinstance(value, str),
                "boolean": isinstance(value, bool),
                "number": isinstance(value, (int, float)) and not isinstance(value, bool),
                "integer": isinstance(value, int) and not isinstance(value, bool), "null": value is None,
            }[n]
        if not ok:
            return errs + [f"{path}: expected {t}, got {type(value).__name__}"]
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: expected {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {value!r} not in {schema['enum']}")
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        errs.append(f"{path}: {value!r} does not match {schema['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path}: {value} < {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errs.append(f"{path}: {value} > {schema['maximum']}")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errs.append(f"{path}: {value} <= {schema['exclusiveMinimum']}")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errs.append(f"{path}: missing {key}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for key, val in value.items():
            if key in props:
                errs += validate(val, props[key], root, f"{path}.{key}")
            elif extra is False:
                errs.append(f"{path}: unexpected property {key}")
            elif isinstance(extra, dict):
                errs += validate(val, extra, root, f"{path}.{key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errs.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append(f"{path}: more than {schema['maxItems']} items")
        prefix = schema.get("prefixItems", [])
        for i, item in enumerate(value):
            if i < len(prefix):
                errs += validate(item, prefix[i], root, f"{path}[{i}]")
            elif isinstance(schema.get("items"), dict):
                errs += validate(item, schema["items"], root, f"{path}[{i}]")
    return errs
