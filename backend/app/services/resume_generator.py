import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List
from jinja2 import Environment, FileSystemLoader
from app.core.config import settings


class ResumeGenerator:
    """Service for generating PDF resumes from LaTeX templates"""
    
    def __init__(self):
        template_dir = Path(__file__).parent.parent / "templates" / "latex"
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            block_start_string='<BLOCK>',
            block_end_string='</BLOCK>',
            variable_start_string='<VAR>',
            variable_end_string='</VAR>',
            comment_start_string='<#',
            comment_end_string='#>',
        )
        self.temp_dir = Path(settings.TEMP_DIR)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_resume(
        self,
        template_name: str,
        data: Dict,
    ) -> tuple[str, str]:
        """
        Generate resume PDF from template and data
        
        Args:
            template_name: Name of template (e.g., 'modern', 'classic')
            data: Dictionary containing resume data
        
        Returns:
            Tuple of (pdf_path, latex_source)
        """
        # Load template
        template = self.env.get_template(f"{template_name}.tex")
        
        # Render LaTeX
        latex_source = template.render(**data)
        
        # Generate PDF
        pdf_path = self._compile_latex(latex_source)
        
        return pdf_path, latex_source
    
    def _compile_latex(self, latex_source: str) -> str:
        """Compile LaTeX source to PDF"""
        # Create temporary directory for compilation
        with tempfile.TemporaryDirectory(dir=self.temp_dir) as tmpdir:
            tmpdir = Path(tmpdir)
            
            # Write LaTeX file
            tex_file = tmpdir / "resume.tex"
            with open(tex_file, 'w', encoding='utf-8') as f:
                f.write(latex_source)
            
            # Compile with pdflatex
            try:
                result = subprocess.run(
                    [
                        settings.LATEX_COMPILER,
                        '-interaction=nonstopmode',
                        '-output-directory=' + str(tmpdir),
                        str(tex_file)
                    ],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                # Check if PDF was created
                pdf_file = tmpdir / "resume.pdf"
                if not pdf_file.exists():
                    raise Exception(f"PDF compilation failed: {result.stderr}")
                
                # Copy PDF to permanent location
                output_dir = self.temp_dir / "output"
                output_dir.mkdir(exist_ok=True)
                
                import uuid
                output_pdf = output_dir / f"resume_{uuid.uuid4()}.pdf"
                
                import shutil
                shutil.copy(pdf_file, output_pdf)
                
                return str(output_pdf)
                
            except subprocess.TimeoutExpired:
                raise Exception("LaTeX compilation timed out")
            except Exception as e:
                raise Exception(f"LaTeX compilation error: {str(e)}")
    
    def format_experience_data(self, experiences: List[Dict]) -> List[Dict]:
        """Format experience data for template"""
        formatted = []
        
        for exp in experiences:
            formatted.append({
                'title': exp.get('job_title', ''),
                'company': exp.get('company', ''),
                'date_range': exp.get('date_range', ''),
                'bullets': exp.get('bullets', [])
            })
        
        return formatted
    
    def escape_latex(self, text: str) -> str:
        """Escape special LaTeX characters"""
        replacements = {
            '&': r'\&',
            '%': r'\%',
            '$': r'\$',
            '#': r'\#',
            '_': r'\_',
            '{': r'\{',
            '}': r'\}',
            '~': r'\textasciitilde{}',
            '^': r'\^{}',
            '\\': r'\textbackslash{}',
        }
        
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        
        return text


resume_generator = ResumeGenerator()
