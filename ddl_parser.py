import re
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from enum import Enum


class DataType(str, Enum):
    VARCHAR = "VARCHAR"
    CHAR = "CHAR"
    TEXT = "TEXT"
    INTEGER = "INTEGER"
    INT = "INT"
    BIGINT = "BIGINT"
    SMALLINT = "SMALLINT"
    FLOAT = "FLOAT"
    DOUBLE = "DOUBLE"
    DECIMAL = "DECIMAL"
    NUMERIC = "NUMERIC"
    DATE = "DATE"
    TIME = "TIME"
    TIMESTAMP = "TIMESTAMP"
    DATETIME = "DATETIME"
    BOOLEAN = "BOOLEAN"
    BOOL = "BOOL"
    UUID = "UUID"
    JSON = "JSON"
    JSONB = "JSONB"
    ARRAY = "ARRAY"
    UNKNOWN = "UNKNOWN"


@dataclass
class Column:
    name: str
    data_type: DataType
    size: Optional[int] = None
    nullable: bool = True
    default: Optional[str] = None
    unique: bool = False
    primary_key: bool = False
    raw_definition: str = ""


@dataclass
class ForeignKey:
    table: str
    column: str
    referenced_table: str
    referenced_column: str


@dataclass
class Table:
    name: str
    columns: List[Column] = field(default_factory=list)
    foreign_keys: List[ForeignKey] = field(default_factory=list)
    primary_keys: List[str] = field(default_factory=list)
    indexes: List[str] = field(default_factory=list)


class DDLParser:
    """Parse DDL statements to extract table structure and constraints."""
    
    def __init__(self, ddl_content: str):
        self.ddl_content = ddl_content.upper()
        self.tables: Dict[str, Table] = {}
        self._parse()
    
    def _parse(self):
        """Parse the DDL content to extract all tables."""
        # Clean up the DDL content
        content = self._clean_ddl_content()
        
        # Split by CREATE TABLE statements
        table_statements = re.split(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?', content, flags=re.IGNORECASE)
        
        for statement in table_statements[1:]:  # Skip the first empty match
            table = self._parse_table(statement)
            if table:
                self.tables[table.name] = table
    
    def _clean_ddl_content(self) -> str:
        """Remove comments and normalize whitespace."""
        content = self.ddl_content
        
        # Remove single-line comments
        content = re.sub(r'--.*', '', content)
        
        # Remove multi-line comments
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        
        # Normalize whitespace
        content = re.sub(r'\s+', ' ', content)
        
        return content
    
    def _parse_table(self, table_statement: str) -> Optional[Table]:
        """Parse a single table definition."""
        # Extract table name
        table_name_match = re.match(r'"?([A-Z_][A-Z0-9_]*)"?\s*\(', table_statement)
        if not table_name_match:
            return None
        
        table_name = table_name_match.group(1).lower()
        table = Table(name=table_name)
        
        # Find the column definitions section
        match = re.search(r'\((.+)\)', table_statement, re.DOTALL)
        if not match:
            return None
        
        definitions_section = match.group(1)
        
        # Parse column definitions
        self._parse_columns(definitions_section, table)
        
        # Parse constraints
        self._parse_constraints(definitions_section, table)
        
        return table
    
    def _parse_columns(self, definitions_section: str, table: Table):
        """Parse column definitions from the table definition."""
        # Split by commas, but be careful about commas inside parentheses
        column_defs = self._split_column_definitions(definitions_section)
        
        for col_def in column_defs:
            col_def = col_def.strip()
            if not col_def or col_def.startswith('CONSTRAINT') or col_def.startswith('PRIMARY KEY') or col_def.startswith('FOREIGN KEY'):
                continue
            
            column = self._parse_column(col_def)
            if column:
                table.columns.append(column)
    
    def _split_column_definitions(self, definitions_section: str) -> List[str]:
        """Split column definitions by comma, respecting nested parentheses."""
        parts = []
        current = ""
        depth = 0
        
        for char in definitions_section:
            if char == '(':
                depth += 1
                current += char
            elif char == ')':
                depth -= 1
                current += char
            elif char == ',' and depth == 0:
                parts.append(current.strip())
                current = ""
            else:
                current += char
        
        if current.strip():
            parts.append(current.strip())
        
        return parts
    
    def _parse_column(self, col_def: str) -> Optional[Column]:
        """Parse a single column definition."""
        col_def = col_def.strip()
        
        # Extract column name (handle quoted names and _ characters)
        name_match = re.match(r'"?([A-Z_][A-Z0-9_]*)"?', col_def)
        if not name_match:
            return None
        
        col_name = name_match.group(1).lower()
        
        # Determine data type first
        data_type = self._parse_data_type(col_def)
        
        # Create column with data type
        column = Column(name=col_name, data_type=data_type, raw_definition=col_def)
        
        # Check for NOT NULL
        if 'NOT NULL' in col_def:
            column.nullable = False
        
        # Check for UNIQUE
        if 'UNIQUE' in col_def:
            column.unique = True
        
        # Check for PRIMARY KEY
        if 'PRIMARY KEY' in col_def:
            column.primary_key = True
            column.nullable = False
        
        # Extract size if present (handle both VARCHAR(255) and DECIMAL(10,2))
        size_match = re.search(r'\((\d+)(?:,\s*\d+)?\)', col_def)
        if size_match:
            # Get first number only for size
            sizes = size_match.group(1).split(',')
            if sizes:
                column.size = int(sizes[0].strip())
        
        # Extract default value
        default_match = re.search(r"DEFAULT\s+(.+?)(?:\s+(?:NOT\s+NULL|UNIQUE|PRIMARY|FOREIGN|CHECK|AUTO_INCREMENT)|$|,)", col_def)
        if default_match:
            column.default = default_match.group(1).strip()
        
        return column
    
    def _parse_data_type(self, col_def: str) -> DataType:
        """Extract data type from column definition."""
        col_def_upper = col_def.upper()
        
        # Check for ENUM (treat as VARCHAR for generation purposes)
        if 'ENUM(' in col_def_upper or col_def_upper.startswith('ENUM'):
            return DataType.VARCHAR
        
        # Check for AUTO_INCREMENT (treat as INTEGER)
        if 'AUTO_INCREMENT' in col_def_upper:
            return DataType.INTEGER
        
        # Check for VARCHAR
        if 'VARCHAR' in col_def_upper:
            return DataType.VARCHAR
        
        # Check for CHAR
        if re.search(r'\bCHAR\(', col_def_upper):
            return DataType.CHAR
        
        # Check for TEXT
        if 'TEXT' in col_def_upper:
            return DataType.TEXT
        
        # Check for INTEGER
        if 'INTEGER' in col_def_upper or re.search(r'\bINT\b', col_def_upper):
            return DataType.INTEGER
        
        # Check for BIGINT
        if 'BIGINT' in col_def_upper:
            return DataType.BIGINT
        
        # Check for SMALLINT
        if 'SMALLINT' in col_def_upper:
            return DataType.SMALLINT
        
        # Check for DECIMAL/NUMERIC
        if 'DECIMAL' in col_def_upper or 'NUMERIC' in col_def_upper:
            return DataType.DECIMAL
        
        # Check for FLOAT
        if 'FLOAT' in col_def_upper:
            return DataType.FLOAT
        
        # Check for DOUBLE
        if 'DOUBLE' in col_def_upper:
            return DataType.DOUBLE
        
        # Check for BOOLEAN
        if 'BOOLEAN' in col_def_upper or 'BOOL' in col_def_upper:
            return DataType.BOOLEAN
        
        # Check for DATE
        if 'DATE' in col_def_upper:
            return DataType.DATE
        
        # Check for TIMESTAMP
        if 'TIMESTAMP' in col_def_upper:
            return DataType.TIMESTAMP
        
        # Check for DATETIME
        if 'DATETIME' in col_def_upper:
            return DataType.DATETIME
        
        # Check for TIME
        if 'TIME' in col_def_upper:
            return DataType.TIME
        
        # Check for UUID
        if 'UUID' in col_def_upper:
            return DataType.UUID
        
        # Check for JSON
        if 'JSON' in col_def_upper:
            return DataType.JSON
        
        # Check for JSONB
        if 'JSONB' in col_def_upper:
            return DataType.JSONB
        
        # Check for ARRAY
        if 'ARRAY' in col_def_upper or '[]' in col_def_upper:
            return DataType.ARRAY
        
        return DataType.UNKNOWN
    
    def _parse_constraints(self, definitions_section: str, table: Table):
        """Parse table-level constraints."""
        # Parse PRIMARY KEY constraint (inline in column definition)
        pk_match = re.search(r'PRIMARY\s+KEY\s*\(([^)]+)\)', definitions_section, re.IGNORECASE)
        if pk_match:
            pk_columns = [col.strip().strip('"').lower() for col in pk_match.group(1).split(',')]
            table.primary_keys = pk_columns
            # Mark these columns as primary keys
            for col in table.columns:
                if col.name in pk_columns:
                    col.primary_key = True
                    col.nullable = False
        
        # Parse FOREIGN KEY constraints
        fk_matches = re.finditer(
            r'FOREIGN\s+KEY\s*\(([^)]+)\)\s+REFERENCES\s+([A-Z0-9_]+)\s*\(([^)]+)\)',
            definitions_section,
            re.IGNORECASE
        )
        
        for match in fk_matches:
            fk_column = match.group(1).strip().strip('"').lower()
            ref_table = match.group(2).strip().lower()
            ref_column = match.group(3).strip().strip('"').lower()
            
            table.foreign_keys.append(ForeignKey(
                table=table.name,
                column=fk_column,
                referenced_table=ref_table,
                referenced_column=ref_column
            ))
    
    def _extract_enum_values(self, col_def: str) -> List[str]:
        """Extract ENUM values from column definition."""
        enum_match = re.search(r'ENUM\s*\(([^)]+)\)', col_def, re.IGNORECASE)
        if enum_match:
            values = enum_match.group(1).split(',')
            # Remove quotes and trim whitespace
            return [v.strip().strip("'\"") for v in values]
        return []
    
    def get_table_names(self) -> List[str]:
        """Get list of all table names."""
        return list(self.tables.keys())
    
    def get_table(self, table_name: str) -> Optional[Table]:
        """Get a specific table by name."""
        return self.tables.get(table_name)
    
    def get_all_tables(self) -> Dict[str, Table]:
        """Get all tables."""
        return self.tables

