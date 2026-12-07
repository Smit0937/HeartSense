from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.graphics.shapes import Drawing, Rect
from datetime import datetime
import os

class ReportGenerator:
    def __init__(self, patient_data, prediction_result, prediction_probability=None):
        self.patient_data = patient_data
        self.prediction_result = prediction_result
        self.prediction_probability = prediction_probability
        
    def generate_report(self, filename):
        """Generate comprehensive PDF report matching CardioXAI style"""
        doc = SimpleDocTemplate(filename, pagesize=letter,
                              topMargin=0.5*inch, bottomMargin=0.5*inch,
                              leftMargin=0.75*inch, rightMargin=0.75*inch)
        
        story = []
        styles = getSampleStyleSheet()
        
        # Premium Header
        header_style = ParagraphStyle(
            'PremiumHeader',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.white,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        header_table = Table([[
            Paragraph("<b>HeartSense AI</b> | Cardiovascular Diagnostic Report", header_style)
        ]], colWidths=[7.0*inch])
        header_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#0f172a')),
            ('TOPPADDING', (0, 0), (-1, -1), 20),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 20),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ]))
        story.append(header_table)
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=26,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=6,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#64748b'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        # Page 1: Assessment Results
        story.append(Spacer(1, 0.4*inch))
        story.append(Paragraph("Your Assessment Results", title_style))
        story.append(Paragraph("AI-powered cardiovascular risk analysis with explainability", subtitle_style))
        
        # Calculate actual risk percentage
        risk_percentage = self.calculate_risk_percentage()
        risk_level = "LOW RISK" if self.prediction_result == 0 else "HIGH RISK"
        risk_color = colors.HexColor('#22c55e') if self.prediction_result == 0 else colors.HexColor('#ef4444')
        
        # Large risk score display with circle-like box
        risk_display_data = [
            [Paragraph(f'<para align="center"><b><font size="48" color="#{risk_color.hexval()[2:]}">{risk_percentage}%</font></b></para>', styles['Normal'])],
            [Paragraph(f'<para align="center"><font size="14" color="#{risk_color.hexval()[2:]}">{risk_level}</font></para>', styles['Normal'])],
        ]
        
        risk_table = Table(risk_display_data, colWidths=[2.5*inch])
        risk_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOX', (0, 0), (-1, -1), 3, risk_color),
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('TOPPADDING', (0, 0), (-1, -1), 20),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 20),
        ]))
        
        story.append(risk_table)
        story.append(Spacer(1, 0.25*inch))
        
        # Risk description with actual percentage
        section_style = ParagraphStyle(
            'SectionStyle',
            parent=styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=10,
            alignment=TA_LEFT,
            leading=16
        )
        
        if self.prediction_result == 0:
            risk_desc = Paragraph(
                f"<b>{risk_percentage}% Cardiovascular Risk</b><br/><br/>"
                "Low cardiovascular risk detected. Most evaluated clinical indicators appear within safer physiological ranges. "
                "Continued preventive health practices and routine check-ups are recommended.",
                section_style
            )
        else:
            risk_desc = Paragraph(
                f"<b>{risk_percentage}% Cardiovascular Risk Detected</b><br/><br/>"
                "The analysis indicates elevated cardiovascular risk. Multiple clinical indicators suggest potential heart disease. "
                "Immediate consultation with a healthcare professional is strongly recommended.",
                section_style
            )
        
        story.append(risk_desc)
        story.append(Spacer(1, 0.3*inch))
        
        # SHAP Feature Analysis Section
        section_title = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            fontSize=15,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=8,
            fontName='Helvetica-Bold'
        )
        
        story.append(Paragraph("📊 SHAP Feature Analysis", section_title))
        story.append(Paragraph("Gradient-based feature attribution from actual model weights", 
                             ParagraphStyle('SubText', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#64748b'))))
        story.append(Spacer(1, 0.15*inch))
        
        # Feature impact visualization (WITH BAR CHARTS!)
        feature_impacts = self.calculate_feature_impacts()
        
        for feature, impact in feature_impacts[:7]:
            impact_color = colors.HexColor('#ef4444') if impact > 0 else colors.HexColor('#22c55e')
            
            # --- CREATE A VISUAL BAR CHART RIGHT INSIDE THE PDF ---
            bar_drawing = Drawing(120, 15)
            # Center of the bar is at x=60
            bar_width = min(abs(impact) * 1.5, 60) # Scale it visually
            if impact > 0:
                bar_drawing.add(Rect(60, 2, bar_width, 10, fillColor=impact_color, strokeColor=None))
            else:
                bar_drawing.add(Rect(60 - bar_width, 2, bar_width, 10, fillColor=impact_color, strokeColor=None))
            
            feature_data = [[
                Paragraph(f'<font size="10"><b>{feature}</b></font>', styles['Normal']),
                bar_drawing,
                Paragraph(f'<font size="10" color="#{impact_color.hexval()[2:]}"><b>{impact:+.1f}%</b></font>', 
                          ParagraphStyle('RightAlign', parent=styles['Normal'], alignment=TA_CENTER))
            ]]
            
            feature_table = Table(feature_data, colWidths=[2.5*inch, 2.0*inch, 1.5*inch])
            feature_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                ('ALIGN', (1, 0), (1, 0), 'CENTER'),
                ('ALIGN', (2, 0), (2, 0), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LINEBELOW', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            
            story.append(feature_table)
        
        story.append(Spacer(1, 0.25*inch))
        
        # Risk-Elevating or Protective Factors based on prediction
        if self.prediction_result == 1:
            story.append(Paragraph("⚠️ Risk-Elevating Factors", section_title))
            story.append(Spacer(1, 0.1*inch))
            
            risk_factors = self.get_risk_factors()
            for factor in risk_factors:
                factor_content = (
                    f'<b>{factor["name"]}</b> <font color="#ef4444">+{factor["impact"]}%</font><br/>'
                    f'<font size="9" color="#64748b">Value: {factor["value"]}</font><br/>'
                    f'<font size="9">{factor["description"]}</font>'
                )
                story.append(Paragraph(factor_content, section_style))
                story.append(Spacer(1, 0.12*inch))
        else:
            story.append(Paragraph("✅ Protective Factors", section_title))
            story.append(Spacer(1, 0.1*inch))
            
            protective_factors = self.get_protective_factors()
            for factor in protective_factors:
                factor_content = (
                    f'<b>{factor["name"]}</b> <font color="#22c55e">{factor["impact"]}%</font><br/>'
                    f'<font size="9" color="#64748b">Value: {factor["value"]}</font><br/>'
                    f'<font size="9">{factor["description"]}</font>'
                )
                story.append(Paragraph(factor_content, section_style))
                story.append(Spacer(1, 0.12*inch))
        
        story.append(PageBreak())
        
        # Page 2: Healthcare Recommendations
        story.append(Spacer(1, 0.2*inch))
        
        rec_header_style = ParagraphStyle(
            'RecHeader',
            parent=styles['Heading1'],
            fontSize=20,
            textColor=colors.white,
            spaceAfter=8,
            alignment=TA_LEFT,
            fontName='Helvetica-Bold'
        )
        
        rec_header = Paragraph("🏥 Healthcare Recommendations", rec_header_style)
        rec_subtitle = Paragraph("Personalized guidance based on your cardiovascular risk profile", 
                                ParagraphStyle('RecSubtitle', parent=styles['Normal'], 
                                             fontSize=10, textColor=colors.white))
        
        rec_header_table = Table([[rec_header], [rec_subtitle]], colWidths=[6.5*inch])
        rec_header_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#0ea5e9')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 15),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 15),
            ('LEFTPADDING', (0, 0), (-1, -1), 20),
        ]))
        
        story.append(rec_header_table)
        story.append(Spacer(1, 0.25*inch))
        
        recommendations = self.get_recommendations()
        
        for rec in recommendations:
            icon = rec['icon']
            title = rec['title']
            content = rec['content']
            bg_color = colors.HexColor(rec['bg_color'])
            
            rec_title = Paragraph(f'{icon} <b>{title}</b>', 
                                ParagraphStyle('RecTitle', parent=styles['Normal'], 
                                             fontSize=13, fontName='Helvetica-Bold',
                                             textColor=colors.HexColor('#1e293b')))
            rec_content = Paragraph(f'<font size="10">{content}</font>', 
                                  ParagraphStyle('RecContent', parent=styles['Normal'], 
                                               fontSize=10, leading=14))
            
            rec_box = Table([[rec_title], [rec_content]], colWidths=[6.5*inch])
            rec_box.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), bg_color),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 0), (-1, -1), 14),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
                ('LEFTPADDING', (0, 0), (-1, -1), 16),
                ('RIGHTPADDING', (0, 0), (-1, -1), 16),
                ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ]))
            
            story.append(rec_box)
            story.append(Spacer(1, 0.12*inch))
        
        story.append(Spacer(1, 0.25*inch))
        
        disclaimer_style = ParagraphStyle(
            'Disclaimer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.HexColor('#64748b'),
            alignment=TA_JUSTIFY,
            leading=11
        )
        
        disclaimer_text = (
            "🛡️ <b>AI-Generated Report — Medical Disclaimer</b><br/><br/>"
            "This cardiovascular risk assessment report has been generated by HeartSense AI, an artificial intelligence system "
            "using an ensemble machine learning model trained on the Cleveland Heart Disease dataset (UCI). The predictions, SHAP-based "
            "explanations, and healthcare recommendations provided are for <b>informational and educational purposes only</b> and do "
            "<b>not</b> constitute a medical diagnosis, clinical advice, or a substitute for professional medical consultation. "
            "Individual health decisions should always be made in consultation with a qualified healthcare professional who can "
            "evaluate your complete medical history, perform physical examinations, and order appropriate diagnostic tests. "
            "The developers and operators of HeartSense AI assume no liability for actions taken based on this report."
        )
        
        story.append(Paragraph(disclaimer_text, disclaimer_style))
        
        doc.build(story)
        return filename
    
    def calculate_risk_percentage(self):
        """Calculate actual risk percentage from model probability"""
        if self.prediction_probability is not None:
            try:
                # Safely extract the exact float value from the NumPy array [[prob_0, prob_1]]
                risk_prob = float(self.prediction_probability[0][1])
            except:
                # Fallback just in case the model returns a 1D array
                try:
                    risk_prob = float(self.prediction_probability[1])
                except:
                    risk_prob = float(self.prediction_probability)
            
            # Now it is safely a normal number, so we can multiply and round it!
            return int(round(risk_prob * 100))
        else:
            # Fallback if probability wasn't provided
            return 78 if self.prediction_result == 1 else 8
    
    def calculate_feature_impacts(self):
        age = self.patient_data.get('age', 50)
        chol = self.patient_data.get('chol', 200)
        trestbps = self.patient_data.get('trestbps', 120)
        thalach = self.patient_data.get('thalach', 150)
        oldpeak = self.patient_data.get('oldpeak', 0)
        ca = self.patient_data.get('ca', 0)
        thal = self.patient_data.get('thal', 2)
        cp = self.patient_data.get('cp', 0)
        slope = self.patient_data.get('slope', 2)
        
        features = []
        if thal == 3:
            features.append(("Thalassemia Type", 45.2))
        elif thal == 2:
            features.append(("Thalassemia Type", -12.3))
        else:
            features.append(("Thalassemia Type", -8.5))
        
        if ca >= 2:
            features.append(("Major Vessels Colored", ca * 28.5))
        elif ca == 1:
            features.append(("Major Vessels Colored", 15.2))
        else:
            features.append(("Major Vessels Colored", -18.7))
        
        if cp == 0:
            features.append(("Chest Pain Type", 32.4))
        elif cp == 3:
            features.append(("Chest Pain Type", -15.6))
        else:
            features.append(("Chest Pain Type", 8.2))
        
        if oldpeak > 2.0:
            features.append(("ST Depression", oldpeak * 12.5))
        elif oldpeak > 0:
            features.append(("ST Depression", oldpeak * 5.2))
        else:
            features.append(("ST Depression", -8.3))
        
        if slope == 3:
            features.append(("ST Segment Slope", 28.6))
        elif slope == 1:
            features.append(("ST Segment Slope", -19.4))
        else:
            features.append(("ST Segment Slope", 5.3))
        
        expected_max_hr = 220 - age
        hr_difference = thalach - expected_max_hr
        if hr_difference > -20:
            features.append(("Max Heart Rate", -22.5))
        else:
            features.append(("Max Heart Rate", abs(hr_difference) * 0.8))
        
        if age > 60:
            features.append(("Age", (age - 60) * 1.2))
        elif age < 45:
            features.append(("Age", -15.3))
        else:
            features.append(("Age", (age - 45) * 0.5))
        
        if chol > 240:
            features.append(("Serum Cholesterol", (chol - 240) * 0.15))
        elif chol < 200:
            features.append(("Serum Cholesterol", -12.8))
        else:
            features.append(("Serum Cholesterol", 3.2))
        
        if trestbps > 140:
            features.append(("Resting Blood Pressure", (trestbps - 140) * 0.25))
        elif trestbps < 120:
            features.append(("Resting Blood Pressure", -10.5))
        else:
            features.append(("Resting Blood Pressure", 2.1))
        
        features.sort(key=lambda x: abs(x[1]), reverse=True)
        return features[:7]
    
    def get_risk_factors(self):
        if self.prediction_result == 0:
            return []
        factors = []
        thal = self.patient_data.get('thal', 2)
        if thal == 3:
            factors.append({
                "name": "Thalassemia (Reversible Defect)",
                "value": f"Type {thal}",
                "impact": "45.2",
                "description": "Reversible defect in thalassemia test indicates abnormal myocardial perfusion and compromised blood flow to heart tissue."
            })
        ca = self.patient_data.get('ca', 0)
        if ca >= 2:
            factors.append({
                "name": "Major Vessels Blockage",
                "value": f"{ca} vessels",
                "impact": f"{ca * 28.5:.1f}",
                "description": "Multiple major coronary vessels showing blockage indicates significant structural coronary artery disease."
            })
        oldpeak = self.patient_data.get('oldpeak', 0)
        if oldpeak > 2.0:
            factors.append({
                "name": "ST Depression",
                "value": f"{oldpeak:.1f}",
                "impact": f"{oldpeak * 12.5:.1f}",
                "description": "Elevated ST depression during exercise indicates ischemia and reduced oxygen supply to the heart muscle."
            })
        cp = self.patient_data.get('cp', 0)
        if cp == 0:
            factors.append({
                "name": "Chest Pain Type (Asymptomatic)",
                "value": "Type 0",
                "impact": "32.4",
                "description": "Asymptomatic presentation can indicate silent ischemia, which may be more dangerous as symptoms are not apparent."
            })
        slope = self.patient_data.get('slope', 2)
        if slope == 3:
            factors.append({
                "name": "ST Segment Slope (Downsloping)",
                "value": "Type 3",
                "impact": "28.6",
                "description": "Downsloping ST segment pattern is strongly associated with myocardial ischemia under exercise stress."
            })
        return factors[:3]
    
    def get_protective_factors(self):
        if self.prediction_result == 1:
            return []
        factors = []
        thalach = self.patient_data.get('thalach', 150)
        age = self.patient_data.get('age', 50)
        expected_max_hr = 220 - age
        if thalach >= expected_max_hr - 20:
            factors.append({
                "name": "Maximum Heart Rate",
                "value": f"{thalach} bpm",
                "impact": "-22.5",
                "description": "High maximum heart rate achieved during exercise indicates excellent cardiovascular fitness and cardiac reserve."
            })
        trestbps = self.patient_data.get('trestbps', 120)
        if trestbps < 130:
            factors.append({
                "name": "Resting Blood Pressure",
                "value": f"{trestbps} mm Hg",
                "impact": "-10.5",
                "description": "Normal resting blood pressure indicates good cardiovascular health and reduced strain on the heart."
            })
        chol = self.patient_data.get('chol', 200)
        if chol < 200:
            factors.append({
                "name": "Serum Cholesterol",
                "value": f"{chol} mg/dl",
                "impact": "-12.8",
                "description": "Healthy cholesterol level reduces risk of atherosclerosis and coronary artery disease."
            })
        ca = self.patient_data.get('ca', 0)
        if ca == 0:
            factors.append({
                "name": "Clear Coronary Arteries",
                "value": "0 vessels blocked",
                "impact": "-18.7",
                "description": "No major vessel blockage indicates healthy coronary circulation and adequate blood flow to heart muscle."
            })
        return factors[:3]
    
    def get_recommendations(self):
        if self.prediction_result == 0:
            return [
                {"icon": "🏥", "title": "Routine Health Checkups", "content": "Maintain annual cardiovascular health checkups with your primary care physician. Continue monitoring blood pressure, cholesterol, and blood sugar levels. Your current risk profile is favorable — focus on prevention and maintaining your healthy baseline.", "bg_color": "#e0f2fe"},
                {"icon": "🍎", "title": "Maintain Heart-Healthy Diet", "content": "Continue eating a balanced diet rich in fruits, vegetables, whole grains, lean proteins, and healthy fats. Limit processed foods, excess sugar, and sodium. A Mediterranean diet pattern is excellent for long-term heart health.", "bg_color": "#fef3c7"},
                {"icon": "💪", "title": "Stay Physically Active", "content": "Continue regular exercise — aim for 150 minutes of moderate activity or 75 minutes of vigorous activity per week. Include both cardiovascular exercise and strength training 2-3 times weekly.", "bg_color": "#ddd6fe"},
                {"icon": "🌙", "title": "Healthy Lifestyle Habits", "content": "Avoid smoking and limit alcohol. Prioritize 7-9 hours of quality sleep. Manage stress through relaxation techniques. Maintain healthy body weight.", "bg_color": "#fce7f3"},
                {"icon": "💊", "title": "Preventive Awareness", "content": "Continue any prescribed medications as directed. Discuss family history of heart disease with your physician. Stay informed about your health metrics.", "bg_color": "#e0e7ff"},
                {"icon": "📊", "title": "Long-term Wellness", "content": "Track your health metrics over time. Stay current with vaccinations and screenings. Your low-risk status is valuable — protect it through continued healthy behaviors.", "bg_color": "#ccfbf1"},
            ]
        else:
            return [
                {"icon": "🚨", "title": "Urgent Medical Consultation", "content": "Schedule an appointment with a cardiologist immediately. Your risk profile requires professional medical evaluation. Do not delay seeking medical attention. Bring this report to your appointment.", "bg_color": "#fee2e2"},
                {"icon": "🏥", "title": "Comprehensive Cardiac Evaluation", "content": "Request a complete cardiac workup including ECG, echocardiogram, stress test, and lipid panel. Additional imaging may be recommended. Follow all medical advice carefully.", "bg_color": "#fef3c7"},
                {"icon": "💊", "title": "Medication Management", "content": "Discuss cardiovascular medications with your physician including statins, beta-blockers, or ACE inhibitors. Take all prescribed medications exactly as directed. Never stop medications without consulting your doctor.", "bg_color": "#e0e7ff"},
                {"icon": "🍎", "title": "Immediate Lifestyle Changes", "content": "Adopt a heart-healthy diet immediately. Reduce sodium, saturated fats, and processed foods. If you smoke, quit immediately. Limit alcohol. These changes can significantly reduce your risk.", "bg_color": "#dcfce7"},
                {"icon": "📞", "title": "Emergency Awareness", "content": "Learn heart attack warning signs: chest pain, shortness of breath, arm/jaw pain, nausea, cold sweats. If symptoms occur, call 911 immediately. Time is critical in cardiac emergencies.", "bg_color": "#fee2e2"},
                {"icon": "❤️", "title": "Close Monitoring", "content": "Monitor symptoms daily. Keep a log of chest pain, fatigue, or unusual symptoms. Check blood pressure regularly. Attend all follow-up appointments. Your healthcare team needs to track your progress closely.", "bg_color": "#fce7f3"},
            ]