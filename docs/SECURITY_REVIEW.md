# TASK-24 — Driver boundary review

| Surface | Review finding and control |
|---|---|
| SQL data | Query, DML and routines pass values separately to the driver. The SQL template must be application-controlled. The leading-verb check supports the operation contract and is not a SQL authorization mechanism. |
| Dynamic identifiers | Savepoints, routines and formal argument names validate each unquoted ASCII component. Set OracleConfig.allowed_routines to a frozenset of trusted qualified names per alias to restrict procedure and function calls. Matching ignores case. An empty set disables routine calls. The default None preserves the validated-name API. Bind variables cannot represent identifiers. |
| Authentication and diagnostics | The application supplies credentials to the config. Its repr excludes user, endpoint, password and wallet fields. Keep correlation IDs and aliases nonsecret. Library logging emits structured metadata. Explicit access to fields, dataclass serialization or logging a chained driver traceback in application code can disclose sensitive details. |
| Transport | For structured host targets select protocol="tcps", wallet_location and optional wallet_password. The helper requests server DN matching. Supply wallet material from the application's protected storage. Raw DSN and TNS alias/configuration files are trusted deployment inputs and retain their own Oracle Net settings. |
| Authorization and state | Use an application account with only required object and package grants. Review package-internal commits, autonomous work, package state and session context with the DBA. Grant patterns and routine allowlists complement each other. |
| Verification scope | Offline tests cover invalid identifiers, allowlisted calls, named binding, redaction, sanitized error codes, wallet settings and separation of acquire retry from execution. Oracle grants, certificates, wallet loading and server package behavior require integration testing in the authorized environment. |

Driver behavior for bind values and Oracle Net configuration is described in [Oracle bind documentation](https://python-oracledb.readthedocs.io/en/stable/user_guide/bind.html) and [Oracle connection documentation](https://python-oracledb.readthedocs.io/en/stable/user_guide/connection_handling.html).
