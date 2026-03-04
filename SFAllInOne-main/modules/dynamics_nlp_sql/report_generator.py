"""
Report Generation utilities for exporting query results
Supports CSV, XLSX, and PDF formats with formatting options
"""

import csv
import io
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import xlsxwriter


class ReportGenerator:
    """Generates reports in various formats from query results"""
    
    def __init__(self):
        self.supported_formats = ['csv', 'xlsx', 'pdf']
    
    def generate_report(self, data: List[Dict], metadata: Dict, 
                       format_type: str, options: Dict = None) -> bytes:
        """Generate report in specified format"""
        
        if format_type.lower() not in self.supported_formats:
            raise ValueError(f"Unsupported format: {format_type}. Supported: {self.supported_formats}")
        
        options = options or {}
        
        if format_type.lower() == 'csv':
            return self._generate_csv(data, metadata, options)
        elif format_type.lower() == 'xlsx':
            return self._generate_xlsx(data, metadata, options)
        elif format_type.lower() == 'pdf':
            return self._generate_pdf(data, metadata, options)
    
    def _generate_csv(self, data: List[Dict], metadata: Dict, options: Dict) -> bytes:
        """Generate CSV report"""
        
        if not data:
            return b"No data available"
        
        output = io.StringIO()
        
        # Get field names
        fieldnames = list(data[0].keys()) if data else []
        
        # CSV options
        include_headers = options.get('include_headers', True)
        delimiter = options.get('delimiter', ',')
        quote_char = options.get('quote_char', '"')
        
        writer = csv.DictWriter(
            output, 
            fieldnames=fieldnames,
            delimiter=delimiter,
            quotechar=quote_char,
            quoting=csv.QUOTE_MINIMAL
        )
        
        # Write headers
        if include_headers:
            writer.writeheader()
        
        # Write data
        for row in data:
            # Clean data for CSV
            cleaned_row = {}
            for key, value in row.items():
                if value is None:
                    cleaned_row[key] = ''
                else:
                    cleaned_row[key] = str(value)
            writer.writerow(cleaned_row)
        
        # Add metadata as comments if requested
        if options.get('include_metadata', False):
            output.write(f"\n# Generated on: {datetime.now().isoformat()}")
            output.write(f"\n# Total rows: {metadata.get('row_count', 0)}")
            output.write(f"\n# Execution time: {metadata.get('execution_time', 0):.2f}s")
        
        return output.getvalue().encode('utf-8')
    
    def _generate_xlsx(self, data: List[Dict], metadata: Dict, options: Dict) -> bytes:
        """Generate Excel report with formatting"""
        
        output = io.BytesIO()
        
        if not data:
            # Create empty workbook with message
            workbook = xlsxwriter.Workbook(output, {'in_memory': True})
            worksheet = workbook.add_worksheet('Results')
            worksheet.write(0, 0, 'No data available')
            workbook.close()
            return output.getvalue()
        
        # Create workbook
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Results')
        
        # Define formats
        header_format = workbook.add_format({
            'bold': True,
            'font_color': 'white',
            'bg_color': '#4472C4',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })
        
        data_format = workbook.add_format({
            'border': 1,
            'align': 'left',
            'valign': 'top'
        })
        
        number_format = workbook.add_format({
            'border': 1,
            'align': 'right',
            'num_format': '#,##0.00'
        })
        
        date_format = workbook.add_format({
            'border': 1,
            'align': 'center',
            'num_format': 'yyyy-mm-dd'
        })
        
        # Get columns
        columns = list(data[0].keys()) if data else []
        
        # Write headers
        for col_idx, column in enumerate(columns):
            worksheet.write(0, col_idx, column.replace('_', ' ').title(), header_format)
        
        # Write data
        for row_idx, row in enumerate(data, start=1):
            for col_idx, column in enumerate(columns):
                value = row.get(column)
                
                # Determine format based on data type
                cell_format = data_format
                
                if value is None:
                    worksheet.write(row_idx, col_idx, '', cell_format)
                elif isinstance(value, (int, float)):
                    worksheet.write(row_idx, col_idx, value, number_format)
                elif 'date' in column.lower() or 'time' in column.lower():
                    worksheet.write(row_idx, col_idx, str(value), date_format)
                else:
                    worksheet.write(row_idx, col_idx, str(value), cell_format)
        
        # Auto-adjust column widths
        for col_idx, column in enumerate(columns):
            max_length = max(
                len(str(column)),
                max(len(str(row.get(column, ''))) for row in data[:100])  # Sample first 100 rows
            )
            worksheet.set_column(col_idx, col_idx, min(max_length + 2, 50))
        
        # Add metadata sheet if requested
        if options.get('include_metadata', True):
            meta_sheet = workbook.add_worksheet('Metadata')
            
            meta_data = [
                ['Generated On', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
                ['Total Rows', metadata.get('row_count', 0)],
                ['Execution Time (seconds)', f"{metadata.get('execution_time', 0):.2f}"],
                ['Columns', len(columns)],
                ['Query ID', metadata.get('query_id', 'N/A')]
            ]
            
            for row_idx, (key, value) in enumerate(meta_data):
                meta_sheet.write(row_idx, 0, key, header_format)
                meta_sheet.write(row_idx, 1, value, data_format)
            
            meta_sheet.set_column(0, 0, 20)
            meta_sheet.set_column(1, 1, 30)
        
        workbook.close()
        return output.getvalue()
    
    def _generate_pdf(self, data: List[Dict], metadata: Dict, options: Dict) -> bytes:
        """Generate PDF report"""
        
        output = io.BytesIO()
        
        # PDF options
        page_size = options.get('page_size', 'letter')
        orientation = options.get('orientation', 'portrait')
        
        if page_size.lower() == 'a4':
            pagesize = A4
        else:
            pagesize = letter
        
        # Create document
        doc = SimpleDocTemplate(
            output,
            pagesize=pagesize,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        # Get styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        
        # Build story
        story = []
        
        # Title
        title = options.get('title', 'Dynamics 365 Query Results')
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 12))
        
        # Metadata section
        if options.get('include_metadata', True):
            meta_data = [
                ['Generated On:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
                ['Total Rows:', str(metadata.get('row_count', 0))],
                ['Execution Time:', f"{metadata.get('execution_time', 0):.2f} seconds"],
                ['Query ID:', str(metadata.get('query_id', 'N/A'))]
            ]
            
            meta_table = Table(meta_data, colWidths=[2*inch, 3*inch])
            meta_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ]))
            
            story.append(meta_table)
            story.append(Spacer(1, 20))
        
        # Data table
        if data:
            # Prepare table data
            columns = list(data[0].keys())
            
            # Header row
            table_data = [columns]
            
            # Data rows (limit to prevent huge PDFs)
            max_rows = options.get('max_rows', 1000)
            for row in data[:max_rows]:
                table_data.append([str(row.get(col, '')) for col in columns])
            
            # Create table
            col_widths = [min(2*inch, 6*inch/len(columns)) for _ in columns]
            table = Table(table_data, colWidths=col_widths, repeatRows=1)
            
            # Table styling
            table.setStyle(TableStyle([
                # Header styling
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                
                # Data styling
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                
                # Alternating row colors
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            
            story.append(table)
            
            # Add note if data was truncated
            if len(data) > max_rows:
                story.append(Spacer(1, 12))
                note = Paragraph(
                    f"<i>Note: Results truncated to {max_rows} rows. Total rows: {len(data)}</i>",
                    styles['Normal']
                )
                story.append(note)
        
        else:
            story.append(Paragraph("No data available", styles['Normal']))
        
        # Build PDF
        doc.build(story)
        return output.getvalue()
    
    def get_format_options(self, format_type: str) -> Dict[str, Any]:
        """Get available options for a specific format"""
        
        base_options = {
            'include_metadata': {
                'type': 'boolean',
                'default': True,
                'description': 'Include query metadata in the report'
            }
        }
        
        if format_type.lower() == 'csv':
            return {
                **base_options,
                'include_headers': {
                    'type': 'boolean',
                    'default': True,
                    'description': 'Include column headers'
                },
                'delimiter': {
                    'type': 'string',
                    'default': ',',
                    'options': [',', ';', '\t'],
                    'description': 'Field delimiter'
                },
                'quote_char': {
                    'type': 'string',
                    'default': '"',
                    'description': 'Quote character'
                }
            }
        
        elif format_type.lower() == 'xlsx':
            return {
                **base_options,
                'auto_width': {
                    'type': 'boolean',
                    'default': True,
                    'description': 'Auto-adjust column widths'
                },
                'freeze_header': {
                    'type': 'boolean',
                    'default': True,
                    'description': 'Freeze header row'
                }
            }
        
        elif format_type.lower() == 'pdf':
            return {
                **base_options,
                'title': {
                    'type': 'string',
                    'default': 'Dynamics 365 Query Results',
                    'description': 'Report title'
                },
                'page_size': {
                    'type': 'string',
                    'default': 'letter',
                    'options': ['letter', 'a4'],
                    'description': 'Page size'
                },
                'orientation': {
                    'type': 'string',
                    'default': 'portrait',
                    'options': ['portrait', 'landscape'],
                    'description': 'Page orientation'
                },
                'max_rows': {
                    'type': 'integer',
                    'default': 1000,
                    'description': 'Maximum rows to include (to prevent huge files)'
                }
            }
        
        return base_options
    
    def estimate_file_size(self, data: List[Dict], format_type: str) -> Dict[str, Any]:
        """Estimate the file size for the given data and format"""
        
        if not data:
            return {'estimated_size_bytes': 0, 'estimated_size_mb': 0}
        
        row_count = len(data)
        col_count = len(data[0]) if data else 0
        
        # Rough estimates based on format
        if format_type.lower() == 'csv':
            # Estimate ~50 bytes per cell on average
            estimated_bytes = row_count * col_count * 50
        
        elif format_type.lower() == 'xlsx':
            # Excel files have more overhead
            estimated_bytes = row_count * col_count * 100 + 10000  # Base overhead
        
        elif format_type.lower() == 'pdf':
            # PDF depends on page layout, estimate conservatively
            rows_per_page = 40  # Approximate
            pages = max(1, row_count // rows_per_page)
            estimated_bytes = pages * 50000  # ~50KB per page
        
        else:
            estimated_bytes = 0
        
        return {
            'estimated_size_bytes': estimated_bytes,
            'estimated_size_mb': round(estimated_bytes / (1024 * 1024), 2),
            'row_count': row_count,
            'column_count': col_count
        }
