import textwrap


def build_profile_pdf(profile):
    """Build a simple text PDF from factual profile fields without adding qualifications."""
    user = profile.user
    blocks = [profile.display_name, profile.headline, f'Email: {user.email}' if user.email else '', f'Location: {profile.location}' if profile.location else '', '', 'PROFILE SUMMARY', profile.about, '', 'EDUCATION', profile.education, '', 'SKILLS', profile.skills]
    lines = []
    for block in blocks:
        if block:
            lines.extend(textwrap.wrap(str(block).replace('\r', ''), width=92) or [''])
        else:
            lines.append('')
    pages = [lines[i:i + 55] for i in range(0, len(lines), 55)] or [['']]
    objects = {}
    objects[1] = b'<< /Type /Catalog /Pages 2 0 R >>'
    page_ids = [4 + i * 2 for i in range(len(pages))]
    kids = ' '.join(f'{pid} 0 R' for pid in page_ids)
    objects[2] = f'<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>'.encode('ascii')
    objects[3] = b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'
    for index, page_lines in enumerate(pages):
        page_id = page_ids[index]
        stream_id = page_id + 1
        content = ['BT', '/F1 10 Tf', '50 750 Td', '12 TL']
        for line in page_lines:
            safe = line.encode('ascii', 'replace').decode('ascii')
            safe = safe.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
            content.append(f'({safe}) Tj T*')
        content.append('ET')
        stream = '\n'.join(content).encode('latin-1')
        objects[page_id] = f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {stream_id} 0 R >>'.encode('ascii')
        objects[stream_id] = b'<< /Length ' + str(len(stream)).encode('ascii') + b' >>\nstream\n' + stream + b'\nendstream'
    pdf = bytearray(b'%PDF-1.4\n')
    offsets = [0]
    for index in range(1, max(objects) + 1):
        offsets.append(len(pdf))
        pdf.extend(f'{index} 0 obj\n'.encode('ascii') + objects[index] + b'\nendobj\n')
    xref = len(pdf)
    pdf.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode('ascii'))
    for offset in offsets[1:]:
        pdf.extend(f'{offset:010d} 00000 n \n'.encode('ascii'))
    pdf.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF'.encode('ascii'))
    return bytes(pdf)
