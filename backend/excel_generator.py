from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
from typing import List, Dict
from datetime import datetime
import os

def generate_excel(lots: List[Dict], county: str, output_dir: str) -> str:
    """
    Generate Excel file matching the PE firm's underwriting template.
    Creates one sheet per lot with comps and formulas.
    """
    
    wb = Workbook()
    
    # Remove default sheet
    wb.remove(wb.active)
    
    for i, lot in enumerate(lots):
        # Create sheet for each lot
        address_short = lot.get('address', f'Lot_{i+1}')[:31]  # Excel sheet name limit
        address_short = "".join(c for c in address_short if c not in '[]:*?/\\')  # Remove invalid chars
        
        ws = wb.create_sheet(title=address_short)
        
        _populate_lot_sheet(ws, lot)
    
    # If no lots, create an empty summary sheet
    if not lots:
        ws = wb.create_sheet(title="No Results")
        ws['A1'] = "No lots found matching criteria"
    
    # Generate filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(output_dir, f"{county.replace(' ', '_')}_Lots_{timestamp}.xlsx")
    
    wb.save(filename)
    return filename


def _populate_lot_sheet(ws, lot: Dict):
    """Populate a worksheet with lot data matching the template format."""
    
    # Styles
    bold = Font(bold=True)
    blue_font = Font(color="0000FF")  # Blue for inputs
    header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Column widths
    ws.column_dimensions['A'].width = 50
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 30
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 5
    ws.column_dimensions['F'].width = 15
    ws.column_dimensions['G'].width = 15
    ws.column_dimensions['H'].width = 15
    ws.column_dimensions['I'].width = 12
    ws.column_dimensions['J'].width = 12
    
    # === ROW 1: Listing Link ===
    ws['A1'] = "Listing Link:"
    ws['A1'].font = bold
    ws['B1'] = lot.get('zillow_url', '')
    ws['B1'].font = Font(color="0563C1", underline="single")  # Hyperlink style
    
    # === ROW 3-4: Acquisition Costs ===
    ws['A3'] = "Lot Purchase Price"
    ws['B3'] = lot.get('price', 0)
    ws['B3'].font = blue_font
    ws['B3'].number_format = '#,##0'
    ws['C3'] = "<- Cost of Acquisition (COA)"
    
    ws['A4'] = "Closing Costs"
    ws['B4'] = 1000  # Default, user can change
    ws['B4'].font = blue_font
    ws['B4'].number_format = '#,##0'
    ws['C4'] = "<- Costs paid out to Agent"
    
    # === ROW 6-15: Infill Costs ===
    ws['A6'] = "Infill Costs"
    ws['A6'].font = bold
    ws['C6'] = "(Lot Team to IGNORE B9-B14 Cells)"
    
    ws['A7'] = "Unit Cost"
    ws['B7'] = ""  # Blank for user
    ws['B7'].font = blue_font
    ws['C7'] = "<- Our unit cost"
    
    ws['A8'] = "Installation"
    ws['B8'] = ""
    ws['B8'].font = blue_font
    ws['C8'] = "<- Our install cost"
    
    ws['A9'] = "Permit"
    ws['B9'] = ""
    ws['B9'].font = blue_font
    ws['C9'] = "<- Permit Cost"
    
    ws['A10'] = "AC"
    ws['B10'] = ""
    ws['B10'].font = blue_font
    ws['C10'] = "<- AC Cost"
    
    ws['A11'] = "Electric"
    ws['B11'] = ""
    ws['B11'].font = blue_font
    ws['C11'] = "<- Electric Cost"
    
    ws['A12'] = "Septic"
    ws['B12'] = ""
    ws['B12'].font = blue_font
    ws['C12'] = "<- Septic Cost"
    
    ws['A13'] = "Well"
    ws['B13'] = ""
    ws['B13'].font = blue_font
    ws['C13'] = "<- Well Cost (Included in Septic)"
    
    ws['A14'] = "Concrete, Excavation, Install, Carpentry, Landscape"
    ws['B14'] = ""
    ws['B14'].font = blue_font
    ws['C14'] = "<- Costs"
    
    ws['A15'] = "Insurance"
    ws['B15'] = ""
    ws['B15'].font = blue_font
    ws['C15'] = "<- Insurance"
    
    # === ROW 17-19: Cost Totals ===
    ws['A17'] = "Total Install Cost"
    ws['A17'].font = bold
    ws['B17'] = "=SUM(B8:B14)+B15"
    ws['B17'].number_format = '#,##0'
    ws['C17'] = "<- Total Install Cost"
    
    ws['A18'] = "Total Build Cost"
    ws['A18'].font = bold
    ws['B18'] = "=SUM(B7:B14)"
    ws['B18'].number_format = '#,##0'
    ws['C18'] = "<- Total Build Cost"
    
    ws['A19'] = "Overall Total Cost"
    ws['A19'].font = bold
    ws['B19'] = "=B3+B7+B17+B4"
    ws['B19'].number_format = '#,##0'
    ws['C19'] = "<- COA + Total Build Cost"
    
    # === ROW 21-23: Financing ===
    ws['A21'] = "Unit Financed"
    ws['B21'] = "=B7*0.95"
    ws['B21'].number_format = '#,##0'
    ws['C21'] = "<- 95% of LTC"
    
    ws['A22'] = "Construction Financed"
    ws['B22'] = "=B17*0.8"
    ws['B22'].number_format = '#,##0'
    ws['C22'] = "<- 80% of LTC"
    
    ws['A23'] = "Lot Financed"
    ws['B23'] = "=0.8*B3"
    ws['B23'].number_format = '#,##0'
    ws['C23'] = "<- 80% of LTC"
    
    # === ROW 25-27: Loan Payments ===
    ws['A25'] = "Annual Loan Payment"
    ws['B25'] = "=(B21+B22+B23)*0.12"
    ws['B25'].number_format = '#,##0'
    ws['C25'] = "<- Annual Loan Payment"
    
    ws['A26'] = "Monthly IO"
    ws['B26'] = "=B25/12"
    ws['B26'].number_format = '#,##0.00'
    ws['C26'] = "<- Monthly IO (/12)"
    
    ws['A27'] = "4 month IO"
    ws['B27'] = "=B26*4"
    ws['B27'].number_format = '#,##0.00'
    ws['C27'] = "<- 4 month IO (*4)"
    
    # === ROW 29-30: OOP and Financed ===
    ws['A29'] = "Total Out of Pocket"
    ws['A29'].font = bold
    ws['B29'] = "=(0.05*B7)+(0.2*B17)+(0.2*B3)+B27"
    ws['B29'].number_format = '#,##0.00'
    ws['C29'] = "<- 4 month IO + Total OOP"
    
    ws['A30'] = "Total Financed"
    ws['B30'] = "=B21+B22+B23"
    ws['B30'].number_format = '#,##0'
    ws['C30'] = "<- Total Financed"
    
    # === ROW 32-33: Profit Analysis Headers ===
    ws['A32'] = "Profit Analysis"
    ws['A32'].font = bold
    ws['A32'].fill = header_fill
    
    ws['F32'] = "Profit Analysis - Price per Sqft."
    ws['F32'].font = bold
    ws['F32'].fill = header_fill
    
    # Headers row
    headers = ['Evaluation', 'Total Cost', 'Profit', 'Multiple']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=33, column=col)
        cell.value = header
        cell.font = bold
        cell.fill = header_fill
        cell.border = thin_border
    
    headers2 = ['Price per Sqft.', 'Evaluation', 'Total Cost', 'Profit', 'Multiple']
    for col, header in enumerate(headers2, 6):
        cell = ws.cell(row=33, column=col)
        cell.value = header
        cell.font = bold
        cell.fill = header_fill
        cell.border = thin_border
    
    # === ROW 34-39: Comp Analysis Rows ===
    comps = lot.get('comps', [])
    
    for i in range(6):  # Always show 6 rows for comps
        row = 34 + i
        
        if i < len(comps):
            comp = comps[i]
            comp_price = comp.get('sale_price', 0)
            comp_sqft = comp.get('home_sqft', 0)
            price_per_sqft = comp.get('price_per_sqft', 0)
            
            # Left side - by Evaluation
            ws.cell(row=row, column=1).value = comp_price
            ws.cell(row=row, column=1).number_format = '#,##0'
            
            ws.cell(row=row, column=2).value = "=B3+B4+B7+B17+B27"
            ws.cell(row=row, column=2).number_format = '#,##0'
            
            ws.cell(row=row, column=3).value = f"=A{row}-B{row}"
            ws.cell(row=row, column=3).number_format = '#,##0'
            
            ws.cell(row=row, column=4).value = f"=C{row}/B29"
            ws.cell(row=row, column=4).number_format = '0.00'
            
            # Right side - by Price per Sqft
            ws.cell(row=row, column=6).value = price_per_sqft if price_per_sqft else ""
            ws.cell(row=row, column=6).number_format = '#,##0'
            
            ws.cell(row=row, column=7).value = f"=2000*F{row}"  # Default 2000 sqft home
            ws.cell(row=row, column=7).number_format = '#,##0'
            
            ws.cell(row=row, column=8).value = f"=B{row}"
            ws.cell(row=row, column=8).number_format = '#,##0'
            
            ws.cell(row=row, column=9).value = f"=G{row}-H{row}"
            ws.cell(row=row, column=9).number_format = '#,##0'
            
            ws.cell(row=row, column=10).value = f"=I{row}/B29"
            ws.cell(row=row, column=10).number_format = '0.00'
        else:
            # Empty row for user to fill
            ws.cell(row=row, column=1).value = ""
            ws.cell(row=row, column=2).value = "=B3+B4+B7+B17+B27"
            ws.cell(row=row, column=3).value = f"=A{row}-B{row}"
            ws.cell(row=row, column=4).value = f"=C{row}/B29"
            ws.cell(row=row, column=7).value = f"=2000*F{row}"
            ws.cell(row=row, column=8).value = f"=B{row}"
            ws.cell(row=row, column=9).value = f"=G{row}-H{row}"
            ws.cell(row=row, column=10).value = f"=I{row}/B29"
    
    # === ROW 41-47: Comp Links ===
    ws['A41'] = "Links:"
    ws['A41'].font = bold
    ws['B41'] = "COMP PRICE"
    ws['B41'].font = bold
    
    for i, comp in enumerate(comps[:6]):
        row = 42 + i
        ws.cell(row=row, column=1).value = comp.get('zillow_url', '')
        ws.cell(row=row, column=1).font = Font(color="0563C1", underline="single")
        ws.cell(row=row, column=2).value = comp.get('sale_price', 0)
        ws.cell(row=row, column=2).number_format = '#,##0'
    
    # === ROW 49+: Interactive Lot Checklist ===
    ws['A49'] = "Interactive Lot Checklist"
    ws['A49'].font = bold
    ws['A49'].fill = header_fill
    
    ws['A50'] = "Parameter"
    ws['A50'].font = bold
    ws['B50'] = "Select (Y/N/NA)"
    ws['B50'].font = bold
    
    checklist_items = [
        ("Lots must be a minimum size of 5,000 sqft.", _check_lot_size(lot)),
        ("Land must be cleared.", ""),
        ("Lot should be located in: Tampa, Lakeland, Brandon, Zephyrhills, or Ocala.", _check_location(lot)),
        ("Lot cannot be in a HOA.", _check_hoa(lot)),
        ("IF Utilities exist, Are Utilities Public / Private (Sewer, Water).", ""),
        ("Electric Connection available.", ""),
        ("Copy of the Boundary Survey.", ""),
        ("Copy of the Setback Information.", ""),
        ("Copy of the Floodzone Information / Elevation Certificate.", ""),
        ("Minimum of 5 Lot Comps Provided in Underwriting.", _check_comp_count(lot)),
        ("Lot Comps should be within a 5 mile radius maximum.", "Yes"),
        ("Underwriting must demonstrate a minimum of 1.1x multiple on the lowest Evaluation Comp.", ""),
    ]
    
    for i, (item, value) in enumerate(checklist_items):
        row = 51 + i
        ws.cell(row=row, column=1).value = item
        ws.cell(row=row, column=2).value = value
        ws.cell(row=row, column=2).font = blue_font


def _check_lot_size(lot: Dict) -> str:
    """Check if lot meets minimum size requirement."""
    sqft = lot.get('lot_sqft')
    if sqft and sqft >= 5000:
        return "Yes"
    elif sqft and sqft < 5000:
        return "No"
    return ""


def _check_location(lot: Dict) -> str:
    """Check if lot is in approved location."""
    city = lot.get('city', '').lower() if lot.get('city') else ''
    approved = ['tampa', 'lakeland', 'brandon', 'zephyrhills', 'ocala']
    
    for loc in approved:
        if loc in city:
            return "Yes"
    return ""


def _check_hoa(lot: Dict) -> str:
    """Check HOA status."""
    hoa = lot.get('hoa_status', '').lower()
    if hoa in ['none', 'no hoa', '']:
        return "Yes"
    return "No"


def _check_comp_count(lot: Dict) -> str:
    """Check if minimum comps provided."""
    comps = lot.get('comps', [])
    if len(comps) >= 5:
        return "Yes"
    return f"No ({len(comps)} found)"


def generate_single_lot_excel(lot: Dict, output_dir: str) -> str:
    """Generate Excel for a single lot."""
    return generate_excel([lot], lot.get('city', 'Unknown'), output_dir)
