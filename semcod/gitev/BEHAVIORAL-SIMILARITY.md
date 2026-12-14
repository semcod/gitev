# Behavioral similarity (preview)

Run `gitev-behavior-compare --left module:function --right other:function --cases cases.json --trusted-local` only for trusted local code. Cases are independent JSON records with unique id, args list and optional kwargs object. Compares typed JSON return values, exception type/message and mutations of arguments. Signature equality is reported separately. No proof of equivalence, isolation, timeout, global side-effect detection or execution authority. Use the existing Docker qualification path for untrusted code; native integration is pending.
